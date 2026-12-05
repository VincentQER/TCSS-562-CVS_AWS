package edu.uw.tcss562.tlq;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/** Recovery tests use only synthetic JDBC and Secret doubles. */
class RdsAdminRecoveryTest {
    static class RecoveryFixture extends RdsAdminOnceHandlerTest.Fixture {
        boolean wrongVersion, wrongOwner, wrongProject, rotating, deniedRead, extraVersion, changeAfterLock, changeBeforeDdl;
        @Override java.sql.ResultSet query(String sql, String user) {
            var result = super.query(sql,user);
            if (changeAfterLock && sql.contains("GET_LOCK")) schemaExists=true;
            return result;
        }
        @Override RdsAdminOnceHandler handler() {
            var config = RdsAdminOnceHandlerTest.env(); config.put("INITIALIZATION_ID", RdsAdminOnceHandler.RECOVERY_ID);
            return handler(config);
        }
        @Override public RdsAdminOnceHandler.Metadata describe(String name) {
            if (!secrets.containsKey(name)) return null;
            boolean prepare = name.endsWith("/prepare");
            String arn = prepare ? RdsAdminOnceHandler.PREPARE_ARN : RdsAdminOnceHandler.PREFIX + name + "-ABC123";
            String version = prepare && !wrongVersion ? RdsAdminOnceHandler.PREPARE_VERSION : "00000000-0000-0000-0000-000000000001";
            Map<String,List<String>> versions = new LinkedHashMap<>(); versions.put(version,List.of("AWSCURRENT"));
            if (extraVersion) versions.put("00000000-0000-0000-0000-000000000002",List.of("AWSPREVIOUS"));
            return new RdsAdminOnceHandler.Metadata(arn, wrongOwner ? "unexpected" : RdsAdminOnceHandler.RECOVERY_ID,
                wrongProject ? "unexpected" : "tcss562-sync", versions, rotating);
        }
        @Override public DatabaseCredentials readPinned(String arn, String version) {
            secretReads.add(arn + ":" + version);
            if (deniedRead) throw new IllegalStateException(RdsAdminOnceHandlerTest.LEAK);
            var credential = read(arn);
            if (changeBeforeDdl && arn.contains("/query-")) wrongVersion=true;
            return credential;
        }
        Map<String,Object> event(boolean write) {
            var inspected = handler().handleRequest(Map.of("operation","inspect"),null);
            assertEquals("INSPECTED",inspected.get("status"));
            var event = new LinkedHashMap<String,Object>();
            event.put("operation",write ? "recover" : "recoveryInspect");
            event.put("initializationId",RdsAdminOnceHandler.RECOVERY_ID);
            event.put("prepareSecretArn",RdsAdminOnceHandler.PREPARE_ARN);
            event.put("prepareVersionId",RdsAdminOnceHandler.PREPARE_VERSION);
            event.put("inspectionSha256",inspected.get("inspectionSha256"));
            if (write) { event.put("approvedCharset","utf8mb4"); event.put("approvedCollation","utf8mb4_0900_ai_ci");
                event.put("acknowledgeDdlAutoCommit",true); event.put("acknowledgeNoAutomaticRetry",true); }
            secrets.put(RdsAdminOnceHandler.name("prepare"),new DatabaseCredentials(RdsAdminOnceHandler.user("prepare"),RdsAdminOnceHandlerTest.PASSWORD));
            owners.put(RdsAdminOnceHandler.name("prepare"),RdsAdminOnceHandler.RECOVERY_ID);
            return event;
        }
    }
    static void noWrites(RecoveryFixture f, Map<String,Object> result) {
        assertEquals("STOPPED",result.get("status")); assertTrue(f.writes.isEmpty()); assertEquals(0,f.creates);
        assertFalse(result.toString().contains(RdsAdminOnceHandlerTest.PASSWORD));
        assertFalse(result.toString().contains(RdsAdminOnceHandlerTest.LEAK));
    }
    @Test void recoveryInspectPinsExistingSecretAndNeverLocksOrWrites() {
        var f=new RecoveryFixture(); var event=f.event(false); var result=f.handler().handleRequest(event,null);
        assertEquals("RECOVERY_READY",result.get("status"),result.toString());
        assertEquals(0,f.creates); assertTrue(f.writes.isEmpty());
        assertTrue(f.reads.stream().noneMatch(q->q.contains("GET_LOCK")));
        assertTrue(f.secretReads.contains(RdsAdminOnceHandler.PREPARE_ARN+":"+RdsAdminOnceHandler.PREPARE_VERSION));
        assertFalse(result.toString().contains(RdsAdminOnceHandlerTest.PASSWORD));
    }
    @Test void recoveryReusesPrepareAndCreatesOnlyMissingSecretsThenCanonicalObjects() {
        var f=new RecoveryFixture(); var event=f.event(true);
        var original=new DatabaseCredentials(RdsAdminOnceHandler.user("prepare"),"Aa7!"+"e".repeat(64));
        f.secrets.put(RdsAdminOnceHandler.name("prepare"),original);
        var result=f.handler().handleRequest(event,null);
        assertEquals("RECOVERED",result.get("status"),result.toString());
        assertSame(original,f.secrets.get(RdsAdminOnceHandler.name("prepare")));
        assertEquals(original.password,f.userPasswords.get("tlq_prepare_rds"));
        assertEquals(2,f.creates); assertEquals(3,f.accounts.size()); assertEquals(10,f.writes.size());
        assertFalse(((Map<?,?>)result.get("createdSecretArns")).containsKey("prepare"));
        assertEquals(RdsAdminOnceHandler.PREPARE_ARN,((Map<?,?>)result.get("reusedSecretArns")).get("prepare"));
        assertEquals(List.of(RdsAdminOnceHandler.name("load"),RdsAdminOnceHandler.name("query")),result.get("attemptedSecretNames"));
        assertTrue(f.writes.stream().noneMatch(q->q.startsWith("ALTER")||q.startsWith("DROP")));
        assertFalse(result.toString().contains(RdsAdminOnceHandlerTest.PASSWORD));
    }
    @Test void changedStateAfterLockOrBeforeDdlStopsWithoutSql() {
        var f=new RecoveryFixture(); var event=f.event(true); f.changeAfterLock=true;
        noWrites(f,f.handler().handleRequest(event,null));
        var g=new RecoveryFixture(); var second=g.event(true); g.changeBeforeDdl=true;
        var stopped=g.handler().handleRequest(second,null);
        assertEquals("STOPPED",stopped.get("status")); assertEquals(2,g.creates); assertTrue(g.writes.isEmpty());
        assertEquals(false,stopped.get("ddlMayHaveCommitted"));
    }
    @Test void metadataMismatchesStopBeforeWrites() {
        for(int variant=0;variant<5;variant++) {
            var f=new RecoveryFixture(); var event=f.event(true);
            switch(variant) {case 0->f.wrongVersion=true;case 1->f.wrongOwner=true;case 2->f.wrongProject=true;case 3->f.rotating=true;case 4->f.extraVersion=true;}
            noWrites(f,f.handler().handleRequest(event,null));
        }
    }
    @Test void unexpectedObjectsParametersAndLockStopBeforeWrites() {
        for(int variant=0;variant<6;variant++) {
            var f=new RecoveryFixture(); var event=f.event(true);
            switch(variant) {case 0->f.schemaExists=true;case 1->f.accounts.add("tlq_load_rds");case 2->f.busy=true;
                case 3->f.unsafeMode=true;case 4->f.secrets.put(RdsAdminOnceHandler.name("load"),new DatabaseCredentials("unexpected","synthetic"));case 5->f.tlsMissing=true;}
            noWrites(f,f.handler().handleRequest(event,null));
        }
    }
    @Test void deniedPinnedReadLeaksNothingAndDoesNotWrite() {
        var f=new RecoveryFixture(); var event=f.event(true); f.deniedRead=true;
        noWrites(f,f.handler().handleRequest(event,null));
    }
    @Test void invalidPersistedCredentialAndMissingAcknowledgementStopBeforeWrites() {
        for (int variant=0;variant<4;variant++) {
            var f=new RecoveryFixture(); var event=f.event(true);
            if (variant==0) f.secrets.put(RdsAdminOnceHandler.name("prepare"),new DatabaseCredentials("wrong",RdsAdminOnceHandlerTest.PASSWORD));
            if (variant==1) f.secrets.put(RdsAdminOnceHandler.name("prepare"),new DatabaseCredentials(RdsAdminOnceHandler.user("prepare"),RdsAdminOnceHandlerTest.LEAK));
            if (variant==2) event.put("acknowledgeNoAutomaticRetry",false);
            if (variant==3) event.put("approvedCollation","unexpected");
            noWrites(f,f.handler().handleRequest(event,null));
        }
    }
    @Test void lostCreateResponseStopsWithoutSqlAndCannotBeReplayed() {
        var f=new RecoveryFixture(); var event=f.event(true); f.failCreateAt=1;
        var result=f.handler().handleRequest(event,null);
        assertEquals("STOPPED",result.get("status")); assertEquals(true,result.get("writesMayHaveCommitted"));
        assertEquals(false,result.get("ddlMayHaveCommitted")); assertEquals(1,f.creates); assertTrue(f.writes.isEmpty());
        f.handler().handleRequest(event,null); assertEquals(1,f.creates); assertTrue(f.writes.isEmpty());
    }
    @Test void ddlFailureStopsAndCannotBeReplayed() {
        var f=new RecoveryFixture(); var event=f.event(true); f.failWriteAt=2;
        var result=f.handler().handleRequest(event,null);
        assertEquals("STOPPED",result.get("status")); assertEquals(true,result.get("ddlMayHaveCommitted"));
        int writes=f.writes.size(); f.handler().handleRequest(event,null); assertEquals(writes,f.writes.size()); assertEquals(2,f.creates);
    }
    @Test void requestPinsCannotBeChanged() {
        for(String key:List.of("initializationId","prepareSecretArn","prepareVersionId","inspectionSha256")) {
            var f=new RecoveryFixture(); var event=f.event(true); event.put(key,"unexpected");
            noWrites(f,f.handler().handleRequest(event,null));
        }
    }
}
