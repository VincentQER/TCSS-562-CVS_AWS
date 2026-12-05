"""Export custom-handler timing from saved files only; never contacts AWS or SQL."""
import argparse
import hashlib
import json
import math
from pathlib import Path

def number(value): return type(value) in (int,float) and math.isfinite(value)
def stats(values):
    return {'sampleCount':len(values),'min':min(values) if values else None,
        'max':max(values) if values else None,'avg':sum(values)/len(values) if values else None}
def load(path): return json.loads(path.read_text(encoding='utf-8-sig'))
def export(directory, runtime=None):
    run=load(directory/'run.json'); summary=load(directory/'summary.json')
    records=[json.loads(line) for line in (directory/'timing.jsonl').read_text().splitlines() if line.strip()]
    if summary['runId']!=run['runId'] or any(r.get('runId')!=run['runId'] for r in records):
        raise ValueError('Timing run identity mismatch')
    if len({r['stepId'] for r in records})!=len(records): raise ValueError('Duplicate timing step')
    functions={}
    for stage in ('transform','load','query'):
        rows=[r for r in records if r['stage']==stage]
        attempts=sum(s['stage']==stage for s in summary['steps'])
        measured=[r['handlerProcessingMs'] for r in rows if r.get('status')=='PASSED' and number(r.get('handlerProcessingMs'))]
        functions[stage]=dict(stats(measured),attemptCount=attempts,missingOrFailedCount=attempts-len(measured))
    latencies=[]; missing=0
    for step in (s for s in summary['steps'] if s['stage']=='load'):
        candidates=[r for r in records if r['stepId']==step['stepId'] and r['stage']=='load']
        if len(candidates)!=1: missing+=1; continue
        row=candidates[0]
        pair=[r for r in records if r['stage']=='transform' and r.get('batchId')==row.get('batchId') and r.get('batchIndex')==row.get('batchIndex')]
        t1=row.get('transformCompletedEpochMs'); t2=row.get('loadHandlerEntryEpochMs'); latency=row.get('handoffLatencyMs')
        if row.get('status')!='PASSED' or not row.get('batchId') or len(pair)!=1 or pair[0].get('status')!='PASSED' or not all(number(x) for x in (t1,t2,latency)) or pair[0].get('transformCompletedEpochMs')!=t1 or latency!=t2-t1:
            missing+=1; continue
        latencies.append(latency)
    result={'runId':run['runId'],'instrumentation':'CUSTOM_HANDLER_TIMESTAMPS_NOT_SAAF','functionProcessingMs':functions,
        'handoffLatencyMs':dict(stats(latencies),missingOrInvalidCount=missing,negativeCount=sum(v<0 for v in latencies)),
        'roundPreparationThroughFinalQueryElapsedMs':summary.get('roundPreparationThroughFinalQueryElapsedMs'),
        'tlqElapsedMs':summary.get('tlqElapsedMs'),'preparationElapsedMs':summary.get('preparationElapsedMs'),
        'batchSize':run.get('batchSize'),'clientScheduling':'Serial Transform then Load, followed by serial Queries',
        'actualRuntimeConfiguration':None,'configurationEvidenceStatus':'NOT_SUPPLIED_UNVERIFIED',
        'clockOffsetBoundMs':None,
        'sourceSha256':{name:hashlib.sha256((directory/name).read_bytes()).hexdigest() for name in ('run.json','summary.json','timing.jsonl')}}
    if runtime:
        config=load(runtime)
        if config.get('runId')!=run['runId']: raise ValueError('Configuration run identity mismatch')
        # Expected safe schema: runId, capturedBefore/AfterUtc, functions and database only.
        allowed={'runId','capturedBeforeUtc','capturedAfterUtc','functions','database','clientConcurrency'}
        if set(config)-allowed: raise ValueError('Unexpected configuration metadata field')
        safe_function={'FunctionName','CodeSha256','RevisionId','MemorySize','Timeout','Runtime','Architectures','State','LastUpdateStatus','ReservedConcurrentExecutions'}
        safe_database={'DBInstanceIdentifier','Engine','EngineVersion','DBInstanceClass','AllocatedStorage','StorageType','Iops','StorageThroughput','MultiAZ','AvailabilityZone','DBParameterGroups','DBInstanceStatus'}
        for stage, samples in config.get('functions',{}).items():
            if stage not in {'transform','prepare-round','load','query'} or set(samples)-{'before','after'}:
                raise ValueError('Unexpected function configuration shape')
            for sample in samples.values():
                if set(sample)-safe_function: raise ValueError('Unsafe function configuration field')
        for sample in config.get('database',{}).values():
            if set(sample)-safe_database: raise ValueError('Unsafe database configuration field')
        result['actualRuntimeConfiguration']=config
        result['configurationEvidenceStatus']='SUPPLIED_READBACK_REQUIRES_BEFORE_AFTER_DRIFT_REVIEW'
        result['sourceSha256']['runtimeConfiguration']=hashlib.sha256(runtime.read_bytes()).hexdigest()
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir',type=Path,required=True); parser.add_argument('--runtime-config',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists(): raise SystemExit('Output exists; refusing overwrite')
    args.output.write_text(json.dumps(export(args.run_dir,args.runtime_config),indent=2)+'\n')

if __name__=='__main__': main()
