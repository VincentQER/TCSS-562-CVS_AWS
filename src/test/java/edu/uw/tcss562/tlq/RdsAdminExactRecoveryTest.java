package edu.uw.tcss562.tlq;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/** Staged exact-version recovery tests; synthetic JDBC/Secrets only. */
class RdsAdminExactRecoveryTest {
    static final String QUERY = RdsAdminOnceHandler.PREFIX + "tcss562-sync/rds-v1/query-QRY123";
    static final String QUERY_VERSION = RdsAdminOnceHandler.creationToken("query", RdsAdminOnceHandler.RECOVERY_ID);
    static class Fixture extends RdsAdminRecoveryTest.RecoveryFixture {
        boolean wrongLoadVersion, wrongCreatedArn, failAfterCreate, changePinOnQueryRead, denyQueryOnly;
        @Override public RdsAdminOnceHandler.Metadata describe(String name) {
            var meta=super.describe(name); if(meta==null) return null;
            String role=name.substring(name.lastIndexOf('/')+1);
            String arn=role.equals("prepare") ? RdsAdminOnceHandler.PREPARE_ARN : role.equals("load") ? RdsAdminOnceHandler.LOAD_ARN : QUERY;
            String version=role.equals("prepare") ? RdsAdminOnceHandler.PREPARE_VERSION : role.equals("load") ? RdsAdminOnceHandler.LOAD_VERSION : QUERY_VERSION;
            if (wrongLoadVersion && role.equals("load")) version="00000000-0000-0000-0000-000000000001";
            if (extraVersion || wrongVersion) return meta;
            return new RdsAdminOnceHandler.Metadata(arn,meta.initializationId(),meta.project(),Map.of(version,List.of("AWSCURRENT")),meta.rotating());
        }
        @Override public RdsAdminOnceHandler.CreatedSecret createRecorded(String role,DatabaseCredentials credential,String id) {
            assertEquals("query",role); String arn=create(role,credential,id);
            if(failAfterCreate) throw new IllegalStateException(RdsAdminOnceHandlerTest.LEAK);
            return new RdsAdminOnceHandler.CreatedSecret(wrongCreatedArn ? RdsAdminOnceHandler.LOAD_ARN : arn,QUERY_VERSION);
        }
        @Override public DatabaseCredentials readPinned(String arn,String version) {
            if(denyQueryOnly && arn.equals(QUERY)) {
                var builder=software.amazon.awssdk.services.secretsmanager.model.SecretsManagerException.builder();
                builder.awsErrorDetails(software.amazon.awssdk.awscore.exception.AwsErrorDetails.builder().errorCode("AccessDeniedException").errorMessage(RdsAdminOnceHandlerTest.LEAK).build());
                builder.requestId("synthetic-request-123"); builder.message(RdsAdminOnceHandlerTest.LEAK);
                throw new RdsAdminOnceHandler.SafeSecretFailure((software.amazon.awssdk.services.secretsmanager.model.SecretsManagerException)builder.build());
            }
            var credential=super.readPinned(arn,version);
            if (changePinOnQueryRead && arn.equals(QUERY)) wrongLoadVersion=true;
            return credential;
        }
        Map<String,Object> staged(String operation) {
            var inspected=handler().handleRequest(Map.of("operation","inspect"),null);
            assertEquals("INSPECTED",inspected.get("status"));
            var e=new LinkedHashMap<String,Object>();
            e.put("operation",operation); e.put("initializationId",RdsAdminOnceHandler.RECOVERY_ID);
            e.put("prepareSecretArn",RdsAdminOnceHandler.PREPARE_ARN); e.put("prepareVersionId",RdsAdminOnceHandler.PREPARE_VERSION);
            e.put("loadSecretArn",RdsAdminOnceHandler.LOAD_ARN); e.put("loadVersionId",RdsAdminOnceHandler.LOAD_VERSION);
            e.put("inspectionSha256",inspected.get("inspectionSha256")); e.put("acknowledgeExactReadAuthorization",true);
            secrets.put(RdsAdminOnceHandler.name("prepare"),new DatabaseCredentials("tlq_prepare_rds","Aa7!"+"a".repeat(64)));
            secrets.put(RdsAdminOnceHandler.name("load"),new DatabaseCredentials("tlq_load_rds","Aa7!"+"b".repeat(64)));
            if(operation.equals("stageQuerySecret")) e.put("acknowledgeCreateQueryOnly",true);
            else {
                seedQuery(); e.put("querySecretArn",QUERY); e.put("queryVersionId",QUERY_VERSION); e.put("queryCreationReceiptSha256","c".repeat(64));
            }
            if(operation.equals("resumeExactRecovery")) {
                e.put("approvedCharset","utf8mb4"); e.put("approvedCollation","utf8mb4_0900_ai_ci");
                e.put("acknowledgeDdlAutoCommit",true); e.put("acknowledgeNoAutomaticRetry",true);
            }
            return e;
        }
        void seedQuery() { secrets.put(RdsAdminOnceHandler.name("query"),new DatabaseCredentials("tlq_query_rds",RdsAdminOnceHandlerTest.PASSWORD)); }
    }
    static void safe(Map<String,Object> result) {
        assertFalse(result.toString().contains(RdsAdminOnceHandlerTest.LEAK));
        assertFalse(result.toString().contains(RdsAdminOnceHandlerTest.PASSWORD));
        assertFalse(result.toString().contains("Aa7!"+"a".repeat(64)));
        assertFalse(result.toString().contains("Aa7!"+"b".repeat(64)));
    }
    @Test void queryCreationReturnsServiceReceiptWithoutQueryReadOrDdl() {
        var f=new Fixture(); var e=f.staged("stageQuerySecret"); var prepare=f.secrets.get(RdsAdminOnceHandler.name("prepare")); var load=f.secrets.get(RdsAdminOnceHandler.name("load"));
        var result=f.handler().handleRequest(e,null);
        assertEquals("QUERY_CREATED_AWAITING_EXACT_AUTHORIZATION",result.get("status"),result.toString());
        assertEquals(QUERY,result.get("queryCreatedArn")); assertEquals(QUERY_VERSION,result.get("queryCreatedVersionId"));
        assertEquals(true,result.get("administratorExactAuthorizationRequired")); assertEquals(1,f.creates); assertTrue(f.writes.isEmpty());
        assertSame(prepare,f.secrets.get(RdsAdminOnceHandler.name("prepare"))); assertSame(load,f.secrets.get(RdsAdminOnceHandler.name("load")));
        assertTrue(f.secretReads.stream().noneMatch(s->s.contains("/query-"))); safe(result);
        f.handler().handleRequest(e,null); assertEquals(1,f.creates);
    }
    @Test void exactInspectionReadsAllPinnedVersionsWithoutLockOrWrites() {
        var f=new Fixture(); var e=f.staged("inspectExactRecovery"); var result=f.handler().handleRequest(e,null);
        assertEquals("EXACT_RECOVERY_READY",result.get("status"),result.toString());
        assertTrue(f.writes.isEmpty()); assertEquals(0,f.creates); assertTrue(f.reads.stream().noneMatch(q->q.contains("GET_LOCK")));
        for(String pin:List.of(RdsAdminOnceHandler.PREPARE_ARN+":"+RdsAdminOnceHandler.PREPARE_VERSION,RdsAdminOnceHandler.LOAD_ARN+":"+RdsAdminOnceHandler.LOAD_VERSION,QUERY+":"+QUERY_VERSION)) assertTrue(f.secretReads.contains(pin));
        safe(result);
    }
    @Test void resumeUsesExistingDistinctCredentialsAndNeverCreatesSecrets() {
        var f=new Fixture(); var e=f.staged("resumeExactRecovery"); var result=f.handler().handleRequest(e,null);
        assertEquals("EXACT_RECOVERED",result.get("status"),result.toString()); assertEquals(0,f.creates); assertEquals(10,f.writes.size());
        assertEquals("Aa7!"+"a".repeat(64),f.userPasswords.get("tlq_prepare_rds"));
        assertEquals("Aa7!"+"b".repeat(64),f.userPasswords.get("tlq_load_rds"));
        assertTrue(((Map<?,?>)result.get("createdSecretArns")).isEmpty()); safe(result);
    }
    @Test void mismatchedPinsOwnershipObjectsOrApprovalStopWithoutWrites() {
        for(int variant=0;variant<8;variant++) {
            var f=new Fixture(); var e=f.staged("resumeExactRecovery");
            switch(variant) {case 0->f.wrongLoadVersion=true;case 1->f.wrongOwner=true;case 2->f.rotating=true;case 3->f.schemaExists=true;
                case 4->f.accounts.add("unexpected-target-account");case 5->e.put("loadSecretArn",QUERY);case 6->e.put("acknowledgeExactReadAuthorization",false);case 7->e.put("queryCreationReceiptSha256","invalid");}
            var result=f.handler().handleRequest(e,null); assertEquals("STOPPED",result.get("status")); assertTrue(f.writes.isEmpty()); assertEquals(0,f.creates); safe(result);
        }
    }
    @Test void queryReadDeniedStopsBeforeDdlAndIsNotSilentlyRetried() {
        var f=new Fixture(); var e=f.staged("resumeExactRecovery"); f.denyQueryOnly=true;
        var result=f.handler().handleRequest(e,null); assertEquals("STOPPED",result.get("status"));
        assertTrue(f.writes.isEmpty()); assertEquals(0,f.creates); safe(result);
        assertEquals("AccessDeniedException",result.get("secretServiceErrorCode"));
        assertEquals("synthetic-request-123",result.get("secretServiceRequestId"));
    }
    @Test void queryCreateLostResponseKeepsObjectAndBlocksReplay() {
        var f=new Fixture(); var e=f.staged("stageQuerySecret"); f.failAfterCreate=true;
        var result=f.handler().handleRequest(e,null); assertEquals("STOPPED",result.get("status"));
        assertEquals(true,result.get("writesMayHaveCommitted")); assertEquals(false,result.get("ddlMayHaveCommitted"));
        assertTrue(f.secrets.containsKey(RdsAdminOnceHandler.name("query"))); assertTrue(f.writes.isEmpty());
        f.handler().handleRequest(e,null); assertEquals(1,f.creates); safe(result);
    }
    @Test void postReadVersionChangeAndDdlFailureBothStopWithoutReplay() {
        var f=new Fixture(); var e=f.staged("resumeExactRecovery"); f.changePinOnQueryRead=true;
        var result=f.handler().handleRequest(e,null); assertEquals("STOPPED",result.get("status")); assertTrue(f.writes.isEmpty());
        var g=new Fixture(); var second=g.staged("resumeExactRecovery"); g.failWriteAt=2;
        var stopped=g.handler().handleRequest(second,null); assertEquals("STOPPED",stopped.get("status")); assertEquals(true,stopped.get("ddlMayHaveCommitted"));
        int count=g.writes.size(); g.handler().handleRequest(second,null); assertEquals(count,g.writes.size()); assertEquals(0,g.creates); safe(stopped);
    }
}
