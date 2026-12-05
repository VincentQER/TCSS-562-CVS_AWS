"""Render reviewable templates and policy documents without contacting AWS."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ACCOUNT = "803964124311"
REGION = "us-east-2"
PREFIX = "tcss562-sync"
FUNCTIONS = ("load", "query", "init")
ENI = ["ec2:CreateNetworkInterface", "ec2:DescribeNetworkInterfaces", "ec2:DescribeSubnets",
       "ec2:DeleteNetworkInterface", "ec2:AssignPrivateIpAddresses", "ec2:UnassignPrivateIpAddresses"]


def ref(name):
    return {"Ref": name}


def attr(name, attribute):
    return {"Fn::GetAtt": [name, attribute]}


def arn(service, resource):
    return f"arn:aws:{service}:{REGION}:{ACCOUNT}:{resource}"


def statement(actions, resources, condition=None, effect="Allow"):
    result = {"Effect": effect, "Action": actions, "Resource": resources}
    if condition:
        result["Condition"] = condition
    return result


def policy(statements):
    return {"Version": "2012-10-17", "Statement": statements}


def regional(actions, resources):
    return statement(actions, resources, {"StringEquals": {"aws:RequestedRegion": REGION}})


def write(name, value):
    (ROOT / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def resource(kind, properties, **extra):
    return {"Type": "AWS::" + kind, "Properties": properties, **extra}


def generate():
    tags = [{"Key": "Project", "Value": PREFIX}]
    resources = {}
    for kind in ("Load", "Query"):
        resources[kind + "Secret"] = resource("SecretsManager::Secret", {
            "Name": PREFIX + "/" + kind.lower(), "Tags": tags,
            "GenerateSecretString": {"SecretStringTemplate": json.dumps({"username": "tlq_" + kind.lower()}),
                "GenerateStringKey": "password", "PasswordLength": 40,
                "ExcludePunctuation": True, "IncludeSpace": False}},
            DeletionPolicy="Retain", UpdateReplacePolicy="Retain")
    for kind in ("Load", "Query", "Init"):
        name = PREFIX + "-" + kind.lower()
        secret_resources = [ref(kind + "Secret")] if kind != "Init" else [ref("LoadSecret"), ref("QuerySecret")]
        runtime = policy([
            regional(["logs:CreateLogStream", "logs:PutLogEvents"], arn("logs", "log-group:/aws/lambda/" + name + ":*")),
            regional(ENI, "*"),
            statement(ENI, "*", {"ArnEquals": {"lambda:SourceFunctionArn": arn("lambda", "function:" + name)}}, "Deny"),
            regional(["secretsmanager:GetSecretValue"], secret_resources)])
        resources[kind + "Role"] = resource("IAM::Role", {
            "RoleName": name + "-exec", "Tags": tags,
            "AssumeRolePolicyDocument": {"Version": "2012-10-17", "Statement": [{"Effect": "Allow",
                "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}]},
            "Policies": [{"PolicyName": "RuntimeOnly", "PolicyDocument": runtime}]})
    outputs = {k + "Arn": {"Value": attr(k, "Arn") if k.endswith("Role") else ref(k)} for k in resources}
    write("admin-foundation.template.json", {"AWSTemplateFormatVersion": "2010-09-09",
        "Description": "Administrator-only project roles and generated application secrets. No database.",
        "Resources": resources, "Outputs": outputs})

    # Security group placeholders suppress the default unrestricted outbound rule.
    deny_egress = [{"IpProtocol": "tcp", "FromPort": 1, "ToPort": 1, "CidrIp": "127.0.0.1/32"}]
    resources = {}
    for name in ("AppGroup", "DatabaseGroup", "EndpointGroup"):
        resources[name] = resource("EC2::SecurityGroup", {"VpcId": ref("VpcId"),
            "GroupDescription": PREFIX + " " + name, "SecurityGroupEgress": deny_egress, "Tags": tags})
    for name, source, target, port in [("DatabaseIngress", "AppGroup", "DatabaseGroup", 3306),
                                       ("EndpointIngress", "AppGroup", "EndpointGroup", 443)]:
        resources[name] = resource("EC2::SecurityGroupIngress", {"GroupId": ref(target),
            "IpProtocol": "tcp", "FromPort": port, "ToPort": port, "SourceSecurityGroupId": ref(source)})
        resources[name + "Outbound"] = resource("EC2::SecurityGroupEgress", {"GroupId": ref(source),
            "IpProtocol": "tcp", "FromPort": port, "ToPort": port, "DestinationSecurityGroupId": ref(target)})
    role_arns = [f"arn:aws:iam::{ACCOUNT}:role/{PREFIX}-{k}-exec" for k in FUNCTIONS]
    resources["SecretsEndpoint"] = resource("EC2::VPCEndpoint", {"VpcId": ref("VpcId"),
        "VpcEndpointType": "Interface", "ServiceName": "com.amazonaws.us-east-2.secretsmanager",
        "SubnetIds": ref("SubnetIds"), "SecurityGroupIds": [ref("EndpointGroup")], "PrivateDnsEnabled": True,
        "Tags": tags, "PolicyDocument": {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": "*",
            "Action": "secretsmanager:GetSecretValue", "Resource": [ref("LoadSecretArn"), ref("QuerySecretArn"),
                arn("secretsmanager", "secret:rds!cluster-*")],
            "Condition": {"ArnEquals": {"aws:PrincipalArn": role_arns}}}]}})
    resources["SubnetGroup"] = resource("RDS::DBSubnetGroup", {"DBSubnetGroupName": PREFIX + "-db-subnets",
        "DBSubnetGroupDescription": PREFIX + " reviewed subnets", "SubnetIds": ref("SubnetIds"), "Tags": tags})
    resources["Cluster"] = resource("RDS::DBCluster", {"DBClusterIdentifier": PREFIX + "-aurora",
        "Engine": "aurora-mysql", "EngineMode": "provisioned", "EngineVersion": ref("EngineVersion"),
        "StorageType": "aurora", "StorageEncrypted": True, "MasterUsername": "tlq_admin",
        "ManageMasterUserPassword": True, "BackupRetentionPeriod": ref("BackupRetentionDays"),
        "DeletionProtection": True, "CopyTagsToSnapshot": True, "DBSubnetGroupName": ref("SubnetGroup"),
        "VpcSecurityGroupIds": [ref("DatabaseGroup")], "Tags": tags},
        DeletionPolicy="Snapshot", UpdateReplacePolicy="Snapshot")
    resources["Writer"] = resource("RDS::DBInstance", {"DBInstanceIdentifier": PREFIX + "-writer",
        "DBClusterIdentifier": ref("Cluster"), "Engine": "aurora-mysql", "DBInstanceClass": "db.t4g.large",
        "PubliclyAccessible": False, "AutoMinorVersionUpgrade": False,
        "DBSubnetGroupName": ref("SubnetGroup"), "Tags": tags})
    parameters = {"EngineVersion": {"Type": "String", "MinLength": 1,
        "AllowedPattern": "[0-9.]+\\.mysql_aurora\\.[0-9.]+"}, "VpcId": {"Type": "AWS::EC2::VPC::Id"},
        "SubnetIds": {"Type": "List<AWS::EC2::Subnet::Id>"},
        "BackupRetentionDays": {"Type": "Number", "MinValue": 1, "MaxValue": 35},
        "LoadSecretArn": {"Type": "String"}, "QuerySecretArn": {"Type": "String"}}
    write("infrastructure.template.json", {"AWSTemplateFormatVersion": "2010-09-09",
        "Description": "Private single-writer Aurora Standard and Secrets Manager private endpoint. No IAM writes.",
        "Parameters": parameters, "Resources": resources, "Outputs": {
            "Host": {"Value": attr("Cluster", "Endpoint.Address")},
            "MasterSecretArn": {"Value": attr("Cluster", "MasterUserSecret.SecretArn")},
            "AppGroupId": {"Value": ref("AppGroup")}, "EndpointId": {"Value": ref("SecretsEndpoint")},
            "DatabaseGroupId": {"Value": ref("DatabaseGroup")},
            "ClusterId": {"Value": ref("Cluster")}, "WriterId": {"Value": ref("Writer")}}})

    stack_arns = [arn("cloudformation", f"stack/{PREFIX}-{n}/*") for n in ("foundation", "infra")]
    db_arns = [arn("rds", "cluster:" + PREFIX + "-aurora"), arn("rds", "db:" + PREFIX + "-writer"),
               arn("rds", "subgrp:" + PREFIX + "-db-subnets")]
    functions = [arn("lambda", "function:" + PREFIX + "-" + k) for k in FUNCTIONS]
    logs = [arn("logs", "log-group:/aws/lambda/" + PREFIX + "-" + k) for k in FUNCTIONS]
    reads = regional(["rds:DescribeDBEngineVersions", "rds:DescribeOrderableDBInstanceOptions", "ec2:DescribeVpcs",
        "ec2:DescribeSubnets", "ec2:DescribeSecurityGroups", "ec2:DescribeRouteTables", "ec2:DescribeNetworkAcls",
        "ec2:DescribeVpcEndpoints", "ec2:DescribeNetworkInterfaces", "ec2:DescribeAvailabilityZones"], "*")
    vpc_arn = arn("ec2", "vpc/vpc-064db30f86f55ef36")
    scoped_reads = [regional(["rds:DescribeDBClusters"], db_arns[0]),
        regional(["rds:DescribeDBInstances"], db_arns[1]),
        regional(["rds:DescribeDBSubnetGroups"], db_arns[2]),
        regional(["ec2:DescribeVpcAttribute"], vpc_arn)]
    snapshot_arn = arn("rds", "cluster-snapshot:*" + PREFIX + "*")
    subnet_arns = [arn("ec2", "subnet/" + s) for s in
        ("subnet-0e2f2a32aa80c0f5f", "subnet-0bc4a5d74fc15d7c9", "subnet-044ed71eff5575d0b")]
    group_arn = arn("ec2", "security-group/*")
    endpoint_arn = arn("ec2", "vpc-endpoint/*")
    # Generated IDs require wildcard ARN suffixes; tags and VPC must be reviewed before approval.
    request_tags = {"StringEquals": {"aws:RequestedRegion": REGION, "aws:RequestTag/Project": PREFIX}}
    resource_tags = {"StringEquals": {"aws:RequestedRegion": REGION, "ec2:ResourceTag/Project": PREFIX}}
    create_network = [
        statement(["ec2:CreateSecurityGroup"], group_arn, request_tags),
        regional(["ec2:CreateSecurityGroup"], vpc_arn),
        statement(["ec2:CreateVpcEndpoint"], endpoint_arn, request_tags),
        regional(["ec2:CreateVpcEndpoint"], [vpc_arn, *subnet_arns]),
        statement(["ec2:CreateVpcEndpoint"], group_arn, resource_tags),
        statement(["ec2:CreateTags"], [group_arn, endpoint_arn], {"StringEquals": {
            "aws:RequestedRegion": REGION, "ec2:CreateAction": ["CreateSecurityGroup", "CreateVpcEndpoint"],
            "aws:RequestTag/Project": PREFIX}}),
        statement(["ec2:AuthorizeSecurityGroupIngress", "ec2:AuthorizeSecurityGroupEgress",
            "ec2:RevokeSecurityGroupEgress"], group_arn, resource_tags)]
    # Infrastructure is administrator-owned. Managed-secret authorization does not assume Project propagation.
    infrastructure = [reads, *scoped_reads,
        regional(["cloudformation:CreateStack", "cloudformation:DescribeStacks", "cloudformation:DescribeStackEvents",
            "cloudformation:DescribeStackResources", "cloudformation:GetTemplate"], [stack_arns[1]]),
        regional(["cloudformation:DescribeStacks"], [stack_arns[0]]),
        regional(["rds:CreateDBCluster", "rds:CreateDBInstance", "rds:CreateDBSubnetGroup", "rds:AddTagsToResource"], db_arns),
        *create_network, regional(["rds:ListTagsForResource"], db_arns),
        regional(["secretsmanager:CreateSecret", "secretsmanager:TagResource"], arn("secretsmanager", "secret:rds!cluster-*")),
        regional(["kms:DescribeKey"], arn("kms", "key/*"))]
    write("administrator-infrastructure-policy.review.json", policy(infrastructure))
    write("administrator-cleanup-policy.review.json", policy([
        regional(["cloudformation:DeleteStack", "cloudformation:DescribeStacks", "cloudformation:DescribeStackEvents"], stack_arns[1:]),
        regional(["rds:ModifyDBCluster", "rds:DeleteDBCluster"], db_arns[0]),
        regional(["rds:DeleteDBInstance"], db_arns[1]), regional(["rds:DeleteDBSubnetGroup"], db_arns[2]),
        regional(["rds:CreateDBClusterSnapshot"], [db_arns[0], snapshot_arn]),
        regional(["rds:AddTagsToResource"], db_arns),
        statement(["rds:AddTagsToResource"], snapshot_arn,
            {"StringEquals": {"aws:RequestedRegion": REGION, "aws:ResourceTag/Project": PREFIX}}),
        regional(["rds:DescribeDBClusterSnapshots"], [db_arns[0], snapshot_arn]), reads, *scoped_reads,
        statement(["ec2:DeleteSecurityGroup", "ec2:RevokeSecurityGroupIngress", "ec2:RevokeSecurityGroupEgress"], group_arn, resource_tags),
        statement(["ec2:DeleteVpcEndpoints"], endpoint_arn, resource_tags)]))
    # Developers may read stack outputs but cannot create infrastructure, secrets, or Init.
    write("developer-infrastructure-policy.review.json", policy([
        regional(["cloudformation:DescribeStacks"], stack_arns)]))
    app_functions, app_roles, app_logs = functions[:2], role_arns[:2], logs[:2]
    write("developer-functions-policy.review.json", policy([
        regional(["lambda:CreateFunction", "lambda:UpdateFunctionCode", "lambda:UpdateFunctionConfiguration",
            "lambda:GetFunction", "lambda:GetFunctionConfiguration", "lambda:PutFunctionConcurrency"], app_functions),
        statement(["iam:PassRole"], app_roles, {"StringEquals": {"iam:PassedToService": "lambda.amazonaws.com"}}),
        statement(["iam:GetRole"], app_roles),
        regional(["logs:CreateLogGroup", "logs:PutRetentionPolicy", "logs:TagResource"], app_logs + [a + ":*" for a in app_logs]),
        regional(["logs:DescribeLogStreams", "logs:FilterLogEvents"], [a + ":*" for a in app_logs]),
        regional(["lambda:GetFunctionUrlConfig"], app_functions),
        statement(["lambda:CreateFunctionUrlConfig"], app_functions,
            {"StringEquals": {"aws:RequestedRegion": REGION, "lambda:FunctionUrlAuthType": "AWS_IAM"}}),
        statement(["lambda:InvokeFunctionUrl"], app_functions,
            {"StringEquals": {"aws:RequestedRegion": REGION, "lambda:FunctionUrlAuthType": "AWS_IAM"}}),
        statement(["lambda:InvokeFunction"], app_functions,
            {"StringEquals": {"aws:RequestedRegion": REGION}, "Bool": {"lambda:InvokedViaFunctionUrl": "true"}})]))
    write("developer-cleanup-policy.review.json", policy([
        regional(["lambda:DeleteFunction", "lambda:DeleteFunctionUrlConfig", "lambda:GetFunction",
            "lambda:GetFunctionUrlConfig"], app_functions),
        regional(["logs:DeleteLogGroup"], app_logs + [a + ":*" for a in app_logs])]))
    write("administrator-init-policy.review.json", policy([
        regional(["cloudformation:DescribeStacks"], stack_arns),
        regional(["lambda:CreateFunction", "lambda:GetFunction", "lambda:GetFunctionConfiguration",
            "lambda:PutFunctionConcurrency", "lambda:InvokeFunction", "lambda:DeleteFunction"], [functions[2]]),
        statement(["iam:PassRole"], [role_arns[2]], {"StringEquals": {"iam:PassedToService": "lambda.amazonaws.com"}}),
        statement(["iam:GetRole", "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:ListRolePolicies"], [role_arns[2]]),
        regional(["logs:CreateLogGroup", "logs:PutRetentionPolicy", "logs:TagResource", "logs:DeleteLogGroup",
            "logs:DescribeLogStreams", "logs:FilterLogEvents"], [logs[2], logs[2] + ":*"])]))
    write("administrator-bootstrap-policy.review.json", policy([
        regional(["cloudformation:CreateStack", "cloudformation:DeleteStack", "cloudformation:DescribeStacks",
            "cloudformation:DescribeStackEvents", "cloudformation:DescribeStackResources", "cloudformation:GetTemplate"], stack_arns[:1]),
        statement(["iam:CreateRole", "iam:GetRole", "iam:PutRolePolicy", "iam:GetRolePolicy", "iam:DeleteRolePolicy",
            "iam:ListRolePolicies", "iam:ListAttachedRolePolicies", "iam:DeleteRole", "iam:TagRole"], role_arns),
        statement(["iam:CreateServiceLinkedRole"], [f"arn:aws:iam::{ACCOUNT}:role/aws-service-role/rds.amazonaws.com/AWSServiceRoleForRDS"],
            {"StringEquals": {"iam:AWSServiceName": "rds.amazonaws.com"}}),
        statement(["iam:GetRole"], [f"arn:aws:iam::{ACCOUNT}:role/aws-service-role/rds.amazonaws.com/AWSServiceRoleForRDS"]),
        regional(["secretsmanager:CreateSecret", "secretsmanager:DescribeSecret", "secretsmanager:TagResource",
            "secretsmanager:DeleteSecret"], [arn("secretsmanager", "secret:" + PREFIX + "/" + k + "-*") for k in ("load", "query")]),
        regional(["secretsmanager:GetRandomPassword"], "*"),
        regional(["kms:DescribeKey"], arn("kms", "key/*"))]))
    for path in ROOT.glob("*policy.review.json"):
        assert len(json.dumps(json.loads(path.read_text()), separators=(",", ":"))) <= 6144, path.name


if __name__ == "__main__":
    generate()
