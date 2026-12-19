import hashlib
import json
import os
from pathlib import Path
import aws_cdk as cdk
from aws_cdk import (Duration, RemovalPolicy, Size, Stack, aws_appconfig as appconfig, aws_appsync as appsync, aws_athena as athena,
    aws_apigateway as apigw, aws_bedrock as br, aws_bedrockagentcore as ac, aws_cloudfront as cf,
    aws_cloudfront_origins as origins, aws_cloudwatch as cw, aws_cloudwatch_actions as cw_actions,
    aws_dynamodb as ddb, aws_ec2 as ec2, aws_ecr_assets as ecr_assets, aws_events as events,
    aws_events_targets as event_targets, aws_glue as glue, aws_guardduty as gd, aws_iam as iam,
    aws_kinesis as kinesis, aws_kinesisfirehose as firehose, aws_lambda as lam,
    aws_lambda_event_sources as les, aws_logs as logs, aws_s3 as s3, aws_s3_deployment as s3d,
    aws_secretsmanager as sm, aws_sns as sns, aws_sns_subscriptions as subs, aws_sqs as sqs,
    aws_stepfunctions as sfn, aws_stepfunctions_tasks as tasks, aws_synthetics as synthetics,
    aws_wafv2 as waf, triggers)
ROOT = Path(__file__).resolve().parents[1]
AOSP_TEST_CERTS = ",".join([
    "a40da80a59d170caa950cf15c18c454d47a39b26989d8b640ecd745ba71bf5dc",  # AOSP testkey
    "c8a2e9bccf597c2fb6dc66bee293fc13f2fc47ec77bc6b2b0d52c11f51192ab8",  # AOSP platform
    "28bbfe4a7b97e74681dc55c2fbb6ccb8d6c74963733f6af6ae74d8c3a6e879fd",  # AOSP shared
    "465983f7791f2abeb43ea2cbdc7f21a8260b72bc08a55c839fc1a43bc741a81e",  # AOSP media
])

class Shagun(Stack):
    def __init__(self, scope, id, **kw):
        super().__init__(scope, id, **kw)
        is_prod = (self.node.try_get_context("env") or "dev") == "prod"
        data_removal = RemovalPolicy.RETAIN if is_prod else RemovalPolicy.DESTROY
        auto_delete = not is_prod
        is_ap_south = cdk.CfnCondition(
            self, "IsApSouth1", expression=cdk.Fn.condition_equals(cdk.Aws.REGION, "ap-south-1")
        )
        reword_model_id = cdk.Token.as_string(
            cdk.Fn.condition_if(is_ap_south.logical_id, "apac.amazon.nova-micro-v1:0", "us.amazon.nova-micro-v1:0")
        )
        vision_model_id = cdk.Token.as_string(
            cdk.Fn.condition_if(is_ap_south.logical_id, "apac.amazon.nova-lite-v1:0", "us.amazon.nova-lite-v1:0")
        )
        agent_model_id = cdk.Token.as_string(
            cdk.Fn.condition_if(
                is_ap_south.logical_id,
                "in.anthropic.claude-haiku-4-5-20251001-v1:0",
                "us.anthropic.claude-haiku-4-5-20251001-v1:0",
            )
        )

        site = s3.Bucket(self, "Site", block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True, removal_policy=data_removal, auto_delete_objects=auto_delete)
        dist = cf.Distribution(self, "Cdn", default_root_object="index.html",
            default_behavior=cf.BehaviorOptions(origin=origins.S3BucketOrigin.with_origin_access_control(site),
                viewer_protocol_policy=cf.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                response_headers_policy=cf.ResponseHeadersPolicy.SECURITY_HEADERS))
        origin = f"https://{dist.distribution_domain_name}"

        uploads = s3.Bucket(self, "Uploads", block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED, enforce_ssl=True,
            lifecycle_rules=[s3.LifecycleRule(expiration=Duration.days(1))],
            cors=[s3.CorsRule(allowed_methods=[s3.HttpMethods.POST], allowed_origins=[origin],
                              allowed_headers=["*"], max_age=300)],
            removal_policy=data_removal, auto_delete_objects=auto_delete)
        # Private research samples bucket: operator ingest only, never served publicly
        samples = s3.Bucket(self, "Samples", block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED, enforce_ssl=True,
            removal_policy=data_removal, auto_delete_objects=auto_delete)
        table = ddb.Table(self, "Table", partition_key=ddb.Attribute(name="pk", type=ddb.AttributeType.STRING),
            sort_key=ddb.Attribute(name="sk", type=ddb.AttributeType.STRING),
            billing_mode=ddb.BillingMode.PAY_PER_REQUEST, time_to_live_attribute="expires",
            stream=ddb.StreamViewType.NEW_IMAGE,
            point_in_time_recovery_specification=ddb.PointInTimeRecoverySpecification(point_in_time_recovery_enabled=True),
            removal_policy=data_removal)
        trends = s3.Bucket(self, "Trends", block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED, enforce_ssl=True,
            lifecycle_rules=[s3.LifecycleRule(expiration=Duration.days(90))],
            removal_policy=data_removal, auto_delete_objects=auto_delete)
        # no internet gateway, no NAT: the analyzer can reach S3 and DynamoDB and nothing else
        vpc = ec2.Vpc(self, "Iso", max_azs=2, nat_gateways=0, subnet_configuration=[
            ec2.SubnetConfiguration(name="iso", subnet_type=ec2.SubnetType.PRIVATE_ISOLATED)])
        vpc.add_gateway_endpoint("S3", service=ec2.GatewayVpcEndpointAwsService.S3)
        vpc.add_gateway_endpoint("DynamoDB", service=ec2.GatewayVpcEndpointAwsService.DYNAMODB)
        env = {"TABLE": table.table_name, "BUCKET": uploads.bucket_name, "SAMPLES_BUCKET": samples.bucket_name}
        analyze = lam.DockerImageFunction(self, "Analyze",
            code=lam.DockerImageCode.from_image_asset(str(ROOT / "analyzer"), exclude=["__pycache__"]),
            memory_size=3008, timeout=Duration.minutes(5), ephemeral_storage_size=Size.gibibytes(2),
            environment=env, vpc=vpc, tracing=lam.Tracing.ACTIVE)
        uploads.grant_read(analyze, "incoming/*")
        samples.grant_read(analyze, "zips/*")
        samples.grant_read(analyze, "develop/*")
        samples.grant_read(analyze, "test/*")
        samples.grant_read_write(analyze, "facts/*")
        samples.grant_read_write(analyze, "eval/features/*")
        table.grant_read_data(analyze)

        def fn(name, folder, handler, extra=None, timeout=Duration.seconds(30)):
            return lam.Function(self, name, runtime=lam.Runtime.PYTHON_3_12, handler=handler,
                code=lam.Code.from_asset(str(ROOT / folder), exclude=["__pycache__", "Dockerfile"]),
                timeout=timeout, memory_size=512, environment={**env, **(extra or {})},
                tracing=lam.Tracing.ACTIVE)

        # Bedrock Guardrail for optional plain-language family summary (blocks misleading reassurance words)
        guardrail = br.CfnGuardrail(self, "WordGuardrail",
            name=f"{self.stack_name}-guardrail",
            blocked_input_messaging="Blocked by Shagun Check safety policy.",
            blocked_outputs_messaging="Check the deterministic warning details above.",
            word_policy_config=br.CfnGuardrail.WordPolicyConfigProperty(
                words_config=[
                    br.CfnGuardrail.WordConfigProperty(text="safe"),
                    br.CfnGuardrail.WordConfigProperty(text="guaranteed"),
                    br.CfnGuardrail.WordConfigProperty(text="harmless"),
                    br.CfnGuardrail.WordConfigProperty(text="100% secure"),
                ]),
            content_policy_config=br.CfnGuardrail.ContentPolicyConfigProperty(
                filters_config=[
                    br.CfnGuardrail.ContentFilterConfigProperty(type="HATE", input_strength="HIGH", output_strength="HIGH"),
                    br.CfnGuardrail.ContentFilterConfigProperty(type="INSULTS", input_strength="HIGH", output_strength="HIGH"),
                    br.CfnGuardrail.ContentFilterConfigProperty(type="VIOLENCE", input_strength="MEDIUM", output_strength="MEDIUM"),
                ]))
        guardrail_ver = br.CfnGuardrailVersion(self, "WordGuardrailVer", guardrail_identifier=guardrail.attr_guardrail_id)

        finish = fn("Finish", "analyzer", "handler.finish", {
            "IGNORE_CERTS": AOSP_TEST_CERTS,
            "GUARDRAIL_ID": guardrail.attr_guardrail_id,
            "GUARDRAIL_VERSION": guardrail_ver.attr_version,
            "REWORD_MODEL_ID": reword_model_id,
            "ALERT_BUS": "default",
        })
        finish.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel", "bedrock:ApplyGuardrail"],
            resources=["*"],
        ))
        finish.add_to_role_policy(iam.PolicyStatement(
            actions=["events:PutEvents"],
            resources=[f"arn:aws:events:{self.region}:{self.account}:event-bus/default"],
        ))
        failed = fn("Failed", "analyzer", "handler.failed")
        check_tag = fn("CheckTag", "analyzer", "handler.check_tag")
        tag_read_stmt = iam.PolicyStatement(actions=["s3:GetObjectTagging"], resources=[uploads.arn_for_objects("incoming/*")])
        for f in (finish, failed, check_tag):
            f.add_to_role_policy(tag_read_stmt)

        # GuardDuty Malware Protection for S3 on uploads/incoming/ with post-scan tagging
        gd_role = iam.Role(self, "GuardDutyS3Role",
            assumed_by=iam.ServicePrincipal("malware-protection-plan.guardduty.amazonaws.com"))
        gd_policy = iam.Policy(self, "GuardDutyS3Policy", roles=[gd_role], statements=[
            iam.PolicyStatement(sid="AllowManagedRuleToSendS3EventsToGuardDuty",
                actions=["events:PutRule", "events:DeleteRule", "events:PutTargets", "events:RemoveTargets"],
                resources=[f"arn:aws:events:{self.region}:{self.account}:rule/DO-NOT-DELETE-AmazonGuardDutyMalwareProtectionS3*"]),
            iam.PolicyStatement(sid="AllowGuardDutyToMonitorEventBridgeManagedRule",
                actions=["events:DescribeRule", "events:ListTargetsByRule"],
                resources=[f"arn:aws:events:{self.region}:{self.account}:rule/DO-NOT-DELETE-AmazonGuardDutyMalwareProtectionS3*"]),
            iam.PolicyStatement(sid="AllowEnableS3EventBridgeEvents",
                actions=["s3:PutBucketNotification", "s3:GetBucketNotification", "s3:ListBucket"],
                resources=[uploads.bucket_arn]),
            iam.PolicyStatement(sid="AllowPostScanTag",
                actions=["s3:PutObjectTagging", "s3:GetObjectTagging", "s3:PutObjectVersionTagging", "s3:GetObjectVersionTagging"],
                resources=[uploads.arn_for_objects("*")]),
            iam.PolicyStatement(sid="AllowGetObjectToScan",
                actions=["s3:GetObject", "s3:GetObjectVersion"],
                resources=[uploads.arn_for_objects("*")]),
            iam.PolicyStatement(sid="AllowPutValidationObject",
                actions=["s3:PutObject", "s3:DeleteObject"],
                resources=[uploads.arn_for_objects("malware-protection-resource-validation-object")]),
        ])
        gd_plan = gd.CfnMalwareProtectionPlan(self, "UploadsMalwarePlan",
            role=gd_role.role_arn,
            protected_resource=gd.CfnMalwareProtectionPlan.CFNProtectedResourceProperty(
                s3_bucket=gd.CfnMalwareProtectionPlan.S3BucketProperty(
                    bucket_name=uploads.bucket_name, object_prefixes=["incoming/"])),
            actions=gd.CfnMalwareProtectionPlan.CFNActionsProperty(
                tagging=gd.CfnMalwareProtectionPlan.CFNTaggingProperty(status="ENABLED")))
        gd_plan.node.add_dependency(gd_policy)

        mb_secret = sm.Secret.from_secret_name_v2(self, "MbSecret", "shaguncheck/malwarebazaar-auth-key")
        ingest = fn("SampleIngest", "ingest", "handler.handler",
                    {"SAMPLES_BUCKET": samples.bucket_name, "MB_SECRET": mb_secret.secret_name},
                    timeout=Duration.minutes(2))
        mb_secret.grant_read(ingest)
        samples.grant_read_write(ingest, "zips/*")
        samples.grant_read_write(ingest, "develop/*")
        samples.grant_read_write(ingest, "test/*")
        table.grant_read_write_data(finish); table.grant_write_data(failed)

        run = tasks.LambdaInvoke(self, "Static analysis", lambda_function=analyze, payload_response_only=True)
        done = tasks.LambdaInvoke(self, "Link and explain", lambda_function=finish, payload_response_only=True)
        bad = tasks.LambdaInvoke(self, "Could not check", lambda_function=failed, payload_response_only=True)
        check_ok = tasks.LambdaInvoke(self, "Check GuardDuty tag", lambda_function=check_tag, payload_response_only=True)
        wait_ok = sfn.Wait(self, "Wait for GuardDuty", time=sfn.WaitTime.duration(Duration.seconds(5)))
        wait_ok.next(check_ok)
        gd_choice = (sfn.Choice(self, "GuardDuty tag ready?")
            .when(sfn.Condition.boolean_equals("$.gd_ready", True), done)
            .otherwise(wait_ok))
        check_ok.next(gd_choice)

        check_err = tasks.LambdaInvoke(self, "Check GuardDuty on error", lambda_function=check_tag, payload_response_only=True)
        wait_err = sfn.Wait(self, "Wait for GuardDuty on error", time=sfn.WaitTime.duration(Duration.seconds(5)))
        wait_err.next(check_err)
        gd_err_choice = (sfn.Choice(self, "GuardDuty error tag ready?")
            .when(sfn.Condition.boolean_equals("$.gd_ready", True), bad)
            .otherwise(wait_err))
        check_err.next(gd_err_choice)

        run.add_catch(check_err, result_path="$.error")
        done.add_catch(bad, result_path="$.error")
        log = logs.LogGroup(self, "FlowLogs", retention=logs.RetentionDays.TWO_WEEKS, removal_policy=data_removal)
        machine = sfn.StateMachine(self, "Flow", definition_body=sfn.DefinitionBody.from_chainable(run.next(check_ok)),
            timeout=Duration.minutes(8), tracing_enabled=True,
            logs=sfn.LogOptions(destination=log, level=sfn.LogLevel.ERROR, include_execution_data=False))

        # F31: Parallel Step Functions Map for multi-file batch checks (per-item Catch isolates failures)
        batch_run = tasks.LambdaInvoke(self, "BatchStaticAnalysis", lambda_function=analyze, payload_response_only=True)
        batch_done = tasks.LambdaInvoke(self, "BatchLinkExplain", lambda_function=finish, payload_response_only=True)
        batch_bad = tasks.LambdaInvoke(self, "BatchCouldNotCheck", lambda_function=failed, payload_response_only=True)
        batch_run.add_catch(batch_bad, result_path="$.error")
        batch_done.add_catch(batch_bad, result_path="$.error")
        batch_map = sfn.Map(self, "BatchCheckMap", max_concurrency=5, items_path="$.items")
        batch_map.item_processor(batch_run.next(batch_done))
        batch_machine = sfn.StateMachine(
            self, "BatchFlow",
            definition_body=sfn.DefinitionBody.from_chainable(batch_map),
            timeout=Duration.minutes(10),
            tracing_enabled=True,
        )

        pause_fn = fn("PauseApproval", "analyzer", "handler.pause_approval")
        finalize_fn = fn("FinalizeApproval", "analyzer", "handler.finalize_approval")
        table.grant_read_write_data(pause_fn)
        table.grant_read_write_data(finalize_fn)
        pause_task = tasks.LambdaInvoke(
            self,
            "WaitForHumanApproval",
            lambda_function=pause_fn,
            integration_pattern=sfn.IntegrationPattern.WAIT_FOR_TASK_TOKEN,
            payload=sfn.TaskInput.from_object({"draftId": sfn.JsonPath.string_at("$.draftId"), "taskToken": sfn.JsonPath.task_token}),
        )
        mark_ready = tasks.LambdaInvoke(self, "FinalizeDraftApproval", lambda_function=finalize_fn, payload_response_only=True)
        mark_reject = tasks.LambdaInvoke(
            self,
            "RejectDraftApproval",
            lambda_function=finalize_fn,
            payload=sfn.TaskInput.from_object({"draftId": sfn.JsonPath.string_at("$.draftId"), "decision": "reject"}),
            payload_response_only=True,
        )
        pause_task.add_catch(mark_reject, result_path="$.error")
        approval_machine = sfn.StateMachine(
            self,
            "DraftApproval",
            definition_body=sfn.DefinitionBody.from_chainable(pause_task.next(mark_ready)),
            timeout=Duration.days(7),
            tracing_enabled=True,
        )

        # SQS + DLQ burst buffer between API and Step Functions
        dlq = sqs.Queue(self, "ScanDlq", retention_period=Duration.days(14), encryption=sqs.QueueEncryption.SQS_MANAGED,
            removal_policy=data_removal)
        scan_queue = sqs.Queue(self, "ScanQueue", visibility_timeout=Duration.minutes(1),
            encryption=sqs.QueueEncryption.SQS_MANAGED,
            dead_letter_queue=sqs.DeadLetterQueue(max_receive_count=3, queue=dlq),
            removal_policy=data_removal)
        queue_worker = fn("QueueWorker", "api", "sqs_worker.sqs_worker", {"MACHINE": machine.state_machine_arn})
        machine.grant_start_execution(queue_worker)
        queue_worker.add_event_source(les.SqsEventSource(scan_queue, batch_size=10, report_batch_item_failures=True))

        trend_ingest = fn("TrendIngest", "analyzer", "handler.trend_stream", {"TRENDS_BUCKET": trends.bucket_name})
        trends.grant_write(trend_ingest, "events/*")
        table.grant_read_write_data(trend_ingest)
        trend_ingest.add_event_source(les.DynamoEventSource(
            table, starting_position=lam.StartingPosition.TRIM_HORIZON, batch_size=25, retry_attempts=2))

        glue_db_name = f"shagun_trends_{self.stack_name.lower().replace('-', '_')}"
        glue_db = glue.CfnDatabase(self, "TrendsDb", catalog_id=self.account,
            database_input=glue.CfnDatabase.DatabaseInputProperty(name=glue_db_name))
        glue_tbl = glue.CfnTable(self, "TrendsTbl", catalog_id=self.account, database_name=glue_db_name,
            table_input=glue.CfnTable.TableInputProperty(
                name="scan_events", table_type="EXTERNAL_TABLE",
                storage_descriptor=glue.CfnTable.StorageDescriptorProperty(
                    location=f"s3://{trends.bucket_name}/events/",
                    input_format="org.apache.hadoop.mapred.TextInputFormat",
                    output_format="org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat",
                    serde_info=glue.CfnTable.SerdeInfoProperty(serialization_library="org.openx.data.jsonserde.JsonSerDe"),
                    columns=[
                        glue.CfnTable.ColumnProperty(name="dt", type="string"),
                        glue.CfnTable.ColumnProperty(name="verdict", type="string"),
                        glue.CfnTable.ColumnProperty(name="rules", type="array<string>"),
                    ],
                ),
            ))
        glue_tbl.add_dependency(glue_db)
        athena.CfnWorkGroup(self, "TrendsWorkgroup", name=f"{self.stack_name}-trends",
            work_group_configuration=athena.CfnWorkGroup.WorkGroupConfigurationProperty(
                result_configuration=athena.CfnWorkGroup.ResultConfigurationProperty(
                    output_location=f"s3://{trends.bucket_name}/athena-results/")))

        # T4: Anonymous token chain AppSync Event API
        chain_api = appsync.CfnApi(
            self, "ChainEventsApi",
            name=f"{self.stack_name}-chain-events",
            event_config=appsync.CfnApi.EventConfigProperty(
                auth_providers=[appsync.CfnApi.AuthProviderProperty(auth_type="AWS_IAM")],
                connection_auth_modes=[appsync.CfnApi.AuthModeProperty(auth_type="AWS_IAM")],
                default_publish_auth_modes=[appsync.CfnApi.AuthModeProperty(auth_type="AWS_IAM")],
                default_subscribe_auth_modes=[appsync.CfnApi.AuthModeProperty(auth_type="AWS_IAM")],
            ),
        )
        chain_ns = appsync.CfnChannelNamespace(
            self, "ChainEventsNs",
            api_id=chain_api.attr_api_id,
            name="shagun",
        )
        chain_ns.add_dependency(chain_api)

        # T5: Kinesis Data Stream -> Firehose -> S3 spread/ -> Athena saved query (min 5 sessions)
        spread_stream = kinesis.Stream(self, "SpreadStream", shard_count=1, retention_period=Duration.hours(24))
        fh_role = iam.Role(self, "SpreadFirehoseRole", assumed_by=iam.ServicePrincipal("firehose.amazonaws.com"))
        spread_stream.grant_read(fh_role)
        trends.grant_read_write(fh_role, "spread/*")
        fh_stream = firehose.CfnDeliveryStream(
            self, "SpreadFirehose",
            delivery_stream_type="KinesisStreamAsSource",
            kinesis_stream_source_configuration=firehose.CfnDeliveryStream.KinesisStreamSourceConfigurationProperty(
                kinesis_stream_arn=spread_stream.stream_arn, role_arn=fh_role.role_arn
            ),
            extended_s3_destination_configuration=firehose.CfnDeliveryStream.ExtendedS3DestinationConfigurationProperty(
                bucket_arn=trends.bucket_arn,
                role_arn=fh_role.role_arn,
                prefix="spread/",
                error_output_prefix="spread-err/",
                buffering_hints=firehose.CfnDeliveryStream.BufferingHintsProperty(interval_in_seconds=300, size_in_m_bs=1),
                compression_format="UNCOMPRESSED",
            ),
        )
        fh_stream.node.add_dependency(fh_role)
        spread_tbl = glue.CfnTable(
            self, "SpreadTbl", catalog_id=self.account, database_name=glue_db_name,
            table_input=glue.CfnTable.TableInputProperty(
                name="spread_events", table_type="EXTERNAL_TABLE",
                storage_descriptor=glue.CfnTable.StorageDescriptorProperty(
                    location=f"s3://{trends.bucket_name}/spread/",
                    input_format="org.apache.hadoop.mapred.TextInputFormat",
                    output_format="org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat",
                    serde_info=glue.CfnTable.SerdeInfoProperty(serialization_library="org.openx.data.jsonserde.JsonSerDe"),
                    columns=[
                        glue.CfnTable.ColumnProperty(name="dt", type="string"),
                        glue.CfnTable.ColumnProperty(name="session_token", type="string"),
                        glue.CfnTable.ColumnProperty(name="parent_token", type="string"),
                        glue.CfnTable.ColumnProperty(name="verdict", type="string"),
                        glue.CfnTable.ColumnProperty(name="practice", type="boolean"),
                    ],
                ),
            ),
        )
        spread_tbl.add_dependency(glue_db)
        athena.CfnNamedQuery(
            self, "SpreadCurveQuery",
            database=glue_db_name,
            work_group=f"{self.stack_name}-trends",
            name=f"{self.stack_name}-ShagunSpreadCurve",
            description="Reproducible anonymous spread curve excluding practice runs and buckets < 5 sessions",
            query_string=f"SELECT dt, COUNT(DISTINCT session_token) AS sessions FROM {glue_db_name}.spread_events WHERE practice = false GROUP BY dt HAVING COUNT(DISTINCT session_token) >= 5 ORDER BY dt DESC;",
        )

        api_fn = lam.DockerImageFunction(self, "Api",
            code=lam.DockerImageCode.from_image_asset(
                str(ROOT), file="api/Dockerfile",
                exclude=[".git", ".venv", "samples", "infra", "agent", "eval", "tests", "web", "ingest", "docs", "video", "pack", "__pycache__", ".pytest_cache"],
            ),
            memory_size=1024, timeout=Duration.seconds(30), tracing=lam.Tracing.ACTIVE,
            environment={
                **env,
                "MACHINE": machine.state_machine_arn,
                "BATCH_MACHINE": batch_machine.state_machine_arn,
                "APPROVAL_MACHINE": approval_machine.state_machine_arn,
                "QUEUE_URL": scan_queue.queue_url,
                "ALLOW_ORIGIN": origin,
                "IGNORE_CERTS": AOSP_TEST_CERTS,
                "GUARDRAIL_ID": guardrail.attr_guardrail_id,
                "GUARDRAIL_VERSION": guardrail_ver.attr_version,
                "VISION_MODEL_ID": vision_model_id,
                "TRENDS_BUCKET": trends.bucket_name,
                "SPREAD_STREAM": spread_stream.stream_name,
                "APPSYNC_HTTP_ENDPOINT": chain_api.attr_dns_http,
            })
        spread_stream.grant_write(api_fn)
        api_fn.add_to_role_policy(iam.PolicyStatement(
            actions=["appsync:EventPublish"],
            resources=[f"arn:aws:appsync:{self.region}:{self.account}:apis/{chain_api.attr_api_id}/*"],
        ))
        uploads.grant_read_write(api_fn, "incoming/*")
        uploads.grant_read_write(api_fn, "reports/*")
        table.grant_read_write_data(api_fn)
        machine.grant_start_execution(api_fn); batch_machine.grant_start_execution(api_fn); scan_queue.grant_send_messages(api_fn)
        approval_machine.grant_start_execution(api_fn)
        approval_machine.grant_task_response(api_fn)
        api_fn.add_to_role_policy(iam.PolicyStatement(actions=["polly:SynthesizeSpeech"], resources=["*"]))
        api_fn.add_to_role_policy(iam.PolicyStatement(actions=["bedrock:InvokeModel", "bedrock:ApplyGuardrail"], resources=["*"]))
        api_fn.add_to_role_policy(iam.PolicyStatement(actions=["transcribe:StartTranscriptionJob", "transcribe:GetTranscriptionJob"], resources=["*"]))
        api_fn.add_to_role_policy(iam.PolicyStatement(actions=["translate:TranslateText"], resources=["*"]))

        seed_signers = triggers.TriggerFunction(self, "SeedSigners",
            runtime=lam.Runtime.PYTHON_3_12, handler="seed_signers.handler",
            code=lam.Code.from_asset(str(ROOT / "analyzer"), exclude=["__pycache__", "Dockerfile"]),
            timeout=Duration.seconds(30), environment={"TABLE": table.table_name})
        table.grant_write_data(seed_signers)
        api = apigw.RestApi(self, "Http", cloud_watch_role=True,
            deploy_options=apigw.StageOptions(throttling_rate_limit=20, throttling_burst_limit=40,
                tracing_enabled=True, metrics_enabled=True),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=[origin],
                allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
                allow_headers=["Content-Type"],
            ))
        apigw_invoke_role = iam.Role(
            self, "ApiGwInvokeRole",
            assumed_by=iam.ServicePrincipal("apigateway.amazonaws.com"),
        )
        api_fn.grant_invoke(apigw_invoke_role)
        # Use an IAM invoke role with direct AWS_PROXY Integration so CDK emits zero per-route Lambda::Permission entries (avoids the 20 KB Lambda policy cap)
        integ = apigw.Integration(
            type=apigw.IntegrationType.AWS_PROXY,
            integration_http_method="POST",
            uri=f"arn:{self.partition}:apigateway:{self.region}:lambda:path/2015-03-31/functions/{api_fn.function_arn}/invocations",
            options=apigw.IntegrationOptions(credentials_role=apigw_invoke_role),
        )
        api.root.add_resource("uploads").add_method("POST", integ)
        scans = api.root.add_resource("scans")
        scans.add_method("POST", integ)
        scans.add_resource("lookup").add_method("POST", integ)
        scans.add_resource("batch").add_method("POST", integ)
        scan_item = scans.add_resource("{id}")
        scan_item.add_method("GET", integ)
        scan_item.add_method("DELETE", integ)
        api.root.add_resource("reports").add_resource("pdf").add_method("POST", integ)
        draft_by_id = api.root.add_resource("drafts").add_resource("{id}")
        draft_by_id.add_resource("submit").add_method("POST", integ, authorization_type=apigw.AuthorizationType.IAM)
        draft_by_id.add_resource("approve").add_method("POST", integ, authorization_type=apigw.AuthorizationType.IAM)
        checks = api.root.add_resource("checks")
        checks.add_resource("text").add_method("POST", integ)
        checks.add_resource("link").add_method("POST", integ)
        checks.add_resource("upi").add_method("POST", integ)
        checks.add_resource("screenshot").add_method("POST", integ)
        voice_in = checks.add_resource("voice-intake")
        voice_in.add_method("POST", integ)
        voice_in.add_resource("{id}").add_method("GET", integ)
        checks.add_resource("voice-triage").add_method("POST", integ)
        api.root.add_resource("translate").add_method("POST", integ)
        helper_links = api.root.add_resource("helper-links")
        helper_links.add_method("POST", integ)
        helper_links.add_resource("{id}").add_method("GET", integ)
        comm = api.root.add_resource("community-reports")
        comm.add_method("POST", integ)
        comm.add_method("GET", integ)
        comm.add_resource("{id}").add_resource("moderate").add_method("POST", integ, authorization_type=apigw.AuthorizationType.IAM)
        fb = api.root.add_resource("feedback")
        fb.add_method("POST", integ)
        fb.add_method("GET", integ, authorization_type=apigw.AuthorizationType.IAM)
        fb.add_resource("{id}").add_resource("resolve").add_method("POST", integ, authorization_type=apigw.AuthorizationType.IAM)
        api.root.add_resource("rules").add_resource("version").add_method("GET", integ)
        api.root.add_resource("trends").add_method("GET", integ)
        api.root.add_resource("voice").add_method("POST", integ)
        rescue_links = api.root.add_resource("rescue-links")
        rescue_links.add_method("POST", integ)
        rescue_links.add_resource("{id}").add_method("GET", integ)
        chain_res = api.root.add_resource("chain")
        chain_res.add_method("GET", integ)
        chain_res.add_resource("edge").add_method("POST", integ)
        api.root.add_resource("spread").add_method("GET", integ)
        def vis(n): return {"cloudWatchMetricsEnabled": True, "metricName": n, "sampledRequestsEnabled": False}
        acl = waf.CfnWebACL(self, "Acl", scope="REGIONAL", default_action={"allow": {}}, visibility_config=vis("acl"),
            rules=[{"name": "rate", "priority": 1, "action": {"block": {}}, "visibilityConfig": vis("rate"),
                    "statement": {"rateBasedStatement": {"limit": 1000, "aggregateKeyType": "IP"}}}])
        waf.CfnWebACLAssociation(self, "AclApi", web_acl_arn=acl.attr_arn, resource_arn=api.deployment_stage.stage_arn)

        s3d.BucketDeployment(self, "Web", destination_bucket=site, distribution=dist,
            sources=[s3d.Source.asset(str(ROOT / "web" / "dist")), s3d.Source.data("config.js", f"window.API='{api.url}';window.AWS_REGION='{self.region}';")])

        # SNS Alerting + CloudWatch Alarms + Operational Dashboard
        alerts_topic = sns.Topic(self, "AlertsTopic", display_name=f"{self.stack_name} Operational Alerts")
        alert_email = self.node.try_get_context("alert_email") or "dev.prashant1901@gmail.com"
        alerts_topic.add_subscription(subs.EmailSubscription(alert_email))

        # F50: Daily retention auditor verifying zero uploaded APKs older than 24h
        retention_fn = fn(
            "RetentionAuditor",
            "analyzer",
            "retention.handler",
            {"UPLOADS_BUCKET": uploads.bucket_name, "TRENDS_BUCKET": trends.bucket_name, "ALERTS_TOPIC": alerts_topic.topic_arn},
        )
        uploads.grant_read_write(retention_fn, "incoming/*")
        uploads.grant_read_write(retention_fn, "reports/*")
        trends.grant_write(retention_fn, "retention-audit/*")
        alerts_topic.grant_publish(retention_fn)
        events.Rule(
            self,
            "DailyRetentionAuditRule",
            schedule=events.Schedule.rate(Duration.days(1)),
            targets=[event_targets.LambdaFunction(retention_fn)],
        )

        events.Rule(
            self,
            "NewCampaignAlertRule",
            event_pattern=events.EventPattern(source=["shaguncheck.analyzer"], detail_type=["NewCampaignDetected"]),
            targets=[event_targets.SnsTopic(alerts_topic)],
        )

        alarm_flow = cw.Alarm(self, "FlowFailed", metric=machine.metric_failed(), threshold=1, evaluation_periods=1)
        alarm_check = cw.Alarm(self, "CouldNotCheck", metric=failed.metric_invocations(), threshold=5, evaluation_periods=1)
        alarm_dlq = cw.Alarm(self, "DlqNotEmpty",
            metric=dlq.metric_approximate_number_of_messages_visible(), threshold=1, evaluation_periods=1)
        alarm_api_5xx = cw.Alarm(self, "Api5xx",
            metric=api.metric_server_error(), threshold=1, evaluation_periods=1)

        # F48: Synthetic canary running every 5m against UI + practice decoy file
        canary_name = f"{self.stack_name.lower()}-prac"[:21]
        practice_sha = hashlib.sha256(b"SHAGUNCHECK-PRACTICE-DECOY-V1").hexdigest()
        canary_role = iam.Role(self, "PracticeCanaryRole", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
        trends.grant_read_write(canary_role, "canary/*")
        canary_role.add_to_policy(iam.PolicyStatement(actions=["s3:GetBucketLocation"], resources=[trends.bucket_arn]))
        canary_role.add_to_policy(iam.PolicyStatement(
            actions=["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
            resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/lambda/cwsyn-{canary_name}-*:*"],
        ))
        canary_role.add_to_policy(iam.PolicyStatement(
            actions=["cloudwatch:PutMetricData"], resources=["*"],
            conditions={"StringEquals": {"cloudwatch:namespace": "CloudWatchSynthetics"}},
        ))
        canary_script = (
            "const https = require('https');\n"
            "function req(url, method = 'GET', body = null) {\n"
            "  return new Promise((resolve, reject) => {\n"
            "    const r = https.request(url, { method, headers: body ? { 'Content-Type': 'application/json' } : {} }, res => {\n"
            "      let d = ''; res.on('data', c => d += c); res.on('end', () => resolve({ code: res.statusCode, body: d }));\n"
            "    }); r.on('error', reject); if (body) r.write(body); r.end();\n"
            "  });\n"
            "}\n"
            "exports.handler = async () => {\n"
            f"  const home = await req('{origin}/');\n"
            "  if (home.code !== 200 || !home.body.toLowerCase().includes('<html')) throw new Error('Home failed ' + home.code);\n"
            f"  const cfg = await req('{origin}/config.js');\n"
            "  if (cfg.code !== 200 || !cfg.body.includes('window.API')) throw new Error('config.js failed ' + cfg.code);\n"
            f"  const apiRes = await req('{api.url}scans/lookup', 'POST', JSON.stringify({{ sha256: '{practice_sha}', name: 'practice-wedding-invite.apk', practice: true }}));\n"
            "  if (apiRes.code !== 200) throw new Error('Lookup failed ' + apiRes.code);\n"
            "  const p = JSON.parse(apiRes.body);\n"
            "  if (!p.practice || p.result?.verdict !== 'danger_signs' || !p.ref_id) throw new Error('Practice payload invalid');\n"
            "};\n"
        )
        synthetics.CfnCanary(
            self, "PracticeCanary",
            name=canary_name,
            artifact_s3_location=f"s3://{trends.bucket_name}/canary",
            execution_role_arn=canary_role.role_arn,
            runtime_version="syn-nodejs-puppeteer-11.0",
            schedule=synthetics.CfnCanary.ScheduleProperty(expression="rate(5 minutes)"),
            start_canary_after_creation=True,
            provisioned_resource_cleanup="AUTOMATIC",
            code=synthetics.CfnCanary.CodeProperty(handler="canary.handler", script=canary_script),
        )
        alarm_canary = cw.Alarm(
            self, "CanaryFailed",
            metric=cw.Metric(namespace="CloudWatchSynthetics", metric_name="Failed", dimensions_map={"CanaryName": canary_name}),
            threshold=1, evaluation_periods=1,
        )
        for al in (alarm_flow, alarm_check, alarm_dlq, alarm_api_5xx, alarm_canary):
            al.add_alarm_action(cw_actions.SnsAction(alerts_topic))

        # F44: AWS AppConfig rules deployment with CloudWatch alarm automatic rollback
        appcfg_mon_role = iam.Role(self, "RulesMonitorRole", assumed_by=iam.ServicePrincipal("appconfig.amazonaws.com"))
        appcfg_mon_role.add_to_policy(iam.PolicyStatement(actions=["cloudwatch:DescribeAlarms"], resources=[alarm_check.alarm_arn]))
        rules_app = appconfig.CfnApplication(self, "RulesApp", name=f"{self.stack_name}-rules")
        rules_env = appconfig.CfnEnvironment(
            self, "RulesEnv",
            application_id=rules_app.ref, name="live",
            monitors=[appconfig.CfnEnvironment.MonitorsProperty(alarm_arn=alarm_check.alarm_arn, alarm_role_arn=appcfg_mon_role.role_arn)],
        )
        rules_prof = appconfig.CfnConfigurationProfile(
            self, "RulesProfile", application_id=rules_app.ref, location_uri="hosted", name="rules-config",
        )
        rules_ver = appconfig.CfnHostedConfigurationVersion(
            self, "RulesVersion",
            application_id=rules_app.ref,
            configuration_profile_id=rules_prof.ref,
            content_type="application/json",
            content=json.dumps({"rules_version": "2026.12-4", "caution_threshold": 3, "danger_threshold": 6, "rollback_on_alarm": True}),
        )
        rules_strat = appconfig.CfnDeploymentStrategy(
            self, "RulesImmediateStrategy",
            name=f"{self.stack_name}-immediate",
            deployment_duration_in_minutes=0, growth_factor=100.0, replicate_to="NONE", final_bake_time_in_minutes=0,
        )
        rules_dep = appconfig.CfnDeployment(
            self, "RulesDeployment",
            application_id=rules_app.ref,
            environment_id=rules_env.ref,
            configuration_profile_id=rules_prof.ref,
            configuration_version=rules_ver.ref,
            deployment_strategy_id=rules_strat.ref,
        )
        rules_dep.add_dependency(rules_env)
        api_fn.add_environment("APPCONFIG_APP", rules_app.ref)
        api_fn.add_environment("APPCONFIG_ENV", rules_env.ref)
        api_fn.add_environment("APPCONFIG_PROFILE", rules_prof.ref)
        api_fn.add_to_role_policy(iam.PolicyStatement(
            actions=["appconfig:StartConfigurationSession", "appconfig:GetLatestConfiguration"],
            resources=[
                f"arn:aws:appconfig:{self.region}:{self.account}:application/{rules_app.ref}/environment/{rules_env.ref}/configuration/{rules_prof.ref}",
            ],
        ))

        dashboard = cw.Dashboard(self, "Dashboard", dashboard_name=f"{self.stack_name}-ops")
        dashboard.add_widgets(
            cw.GraphWidget(title="API Requests & Errors", left=[api.metric_count()],
                right=[api.metric_client_error(), api.metric_server_error()]),
            cw.GraphWidget(title="API Latency p50 / p95 (ms)",
                left=[api.metric_latency(statistic="p50"), api.metric_latency(statistic="p95")]),
            cw.GraphWidget(title="Step Functions Flow",
                left=[machine.metric_started(), machine.metric_succeeded(), machine.metric_failed()]),
            cw.GraphWidget(title="Analyze Duration p50 / p95 & Throttles",
                left=[analyze.metric_duration(statistic="p50"), analyze.metric_duration(statistic="p95")],
                right=[analyze.metric_throttles(), analyze.metric_errors()]),
            cw.GraphWidget(title="SQS Buffer & DLQ",
                left=[scan_queue.metric_approximate_number_of_messages_visible(),
                      dlq.metric_approximate_number_of_messages_visible()]),
        )

        # Investigator Agent on AgentCore Runtime -> AgentCore Gateway -> Cedar Policy -> Lambda tools
        ac_prefix = self.stack_name.replace("-", "_")
        agent_tools_fn = fn("AgentTools", "agent", "gateway_lambda.handler")
        agent_tools_fn.add_to_role_policy(iam.PolicyStatement(
            actions=["dynamodb:Query"],
            resources=[table.table_arn],
            conditions={"ForAllValues:StringLike": {"dynamodb:LeadingKeys": ["IND#*"]}},
        ))
        agent_tools_fn.add_to_role_policy(iam.PolicyStatement(
            actions=["dynamodb:PutItem"],
            resources=[table.table_arn],
            conditions={"ForAllValues:StringLike": {"dynamodb:LeadingKeys": ["DRAFT#*"]}},
        ))

        policy_engine = ac.CfnPolicyEngine(self, "AgentPolicyEngine",
            name=f"{ac_prefix}_policy_engine",
            description="Cedar policy engine permitting only ShagunTools linked_samples and save_draft_report")

        gw_role = iam.Role(self, "AgentGatewayRole",
            assumed_by=iam.ServicePrincipal("bedrock-agentcore.amazonaws.com"))
        agent_tools_fn.grant_invoke(gw_role)
        gw_policy = iam.Policy(self, "AgentGatewayPolicy", roles=[gw_role], statements=[
            iam.PolicyStatement(
                actions=["bedrock-agentcore:AuthorizeAction", "bedrock-agentcore:PartiallyAuthorizeActions",
                         "bedrock-agentcore:GetPolicyEngine", "bedrock-agentcore:GetGateway"],
                resources=[
                    policy_engine.attr_policy_engine_arn,
                    f"{policy_engine.attr_policy_engine_arn}/*",
                    f"arn:aws:bedrock-agentcore:{self.region}:{self.account}:gateway/{self.stack_name.lower()}-gateway*",
                ],
            ),
        ])

        policy_mode = self.node.try_get_context("policy_mode") or "ENFORCE"
        gateway = ac.CfnGateway(self, "AgentGateway",
            name=f"{self.stack_name}-gateway",
            authorizer_type="AWS_IAM",
            protocol_type="MCP",
            role_arn=gw_role.role_arn,
            exception_level="DEBUG",
            policy_engine_configuration=ac.CfnGateway.GatewayPolicyEngineConfigurationProperty(
                arn=policy_engine.attr_policy_engine_arn, mode=policy_mode))
        gateway.node.add_dependency(gw_policy)

        gw_target = ac.CfnGatewayTarget(self, "AgentGatewayTarget",
            name="ShagunTools",
            gateway_identifier=gateway.attr_gateway_identifier,
            credential_provider_configurations=[{"credentialProviderType": "GATEWAY_IAM_ROLE"}],
            target_configuration=ac.CfnGatewayTarget.TargetConfigurationProperty(
                mcp=ac.CfnGatewayTarget.McpTargetConfigurationProperty(
                    lambda_=ac.CfnGatewayTarget.McpLambdaTargetConfigurationProperty(
                        lambda_arn=agent_tools_fn.function_arn,
                        tool_schema=ac.CfnGatewayTarget.ToolSchemaProperty(inline_payload=[
                            ac.CfnGatewayTarget.ToolDefinitionProperty(
                                name="linked_samples",
                                description="List stored malware SHA-256 hashes that share one indicator.",
                                input_schema=ac.CfnGatewayTarget.SchemaDefinitionProperty(
                                    type="object",
                                    properties={
                                        "kind": ac.CfnGatewayTarget.SchemaDefinitionProperty(type="string", description="Indicator kind: cert or host"),
                                        "value": ac.CfnGatewayTarget.SchemaDefinitionProperty(type="string", description="Indicator value"),
                                    },
                                    required=["kind", "value"],
                                ),
                            ),
                            ac.CfnGatewayTarget.ToolDefinitionProperty(
                                name="save_draft_report",
                                description="Save an unapproved takedown report draft citing stored DB samples.",
                                input_schema=ac.CfnGatewayTarget.SchemaDefinitionProperty(
                                    type="object",
                                    properties={
                                        "kind": ac.CfnGatewayTarget.SchemaDefinitionProperty(type="string", description="Indicator kind: cert or host"),
                                        "value": ac.CfnGatewayTarget.SchemaDefinitionProperty(type="string", description="Indicator value"),
                                        "summary": ac.CfnGatewayTarget.SchemaDefinitionProperty(type="string", description="Draft summary"),
                                    },
                                    required=["kind", "value", "summary"],
                                ),
                            ),
                        ]),
                    )
                )
            ))

        ac.CfnPolicy(self, "PermitLinkedSamples",
            name=f"{ac_prefix}_PermitLinkedSamples",
            policy_engine_id=policy_engine.attr_policy_engine_id,
            enforcement_mode="ACTIVE",
            definition=ac.CfnPolicy.PolicyDefinitionProperty(
                cedar=ac.CfnPolicy.CedarPolicyProperty(
                    statement=(
                        'permit(principal is AgentCore::IamEntity, '
                        'action == AgentCore::Action::"ShagunTools___linked_samples", '
                        f'resource == AgentCore::Gateway::"{gateway.attr_gateway_arn}") '
                        'when { context.input has kind && (context.input.kind == "cert" || context.input.kind == "host") };'
                    )
                )
            )).node.add_dependency(gw_target)
        ac.CfnPolicy(self, "PermitSaveDraftReport",
            name=f"{ac_prefix}_PermitSaveDraftReport",
            policy_engine_id=policy_engine.attr_policy_engine_id,
            enforcement_mode="ACTIVE",
            definition=ac.CfnPolicy.PolicyDefinitionProperty(
                cedar=ac.CfnPolicy.CedarPolicyProperty(
                    statement=(
                        'permit(principal is AgentCore::IamEntity, '
                        'action == AgentCore::Action::"ShagunTools___save_draft_report", '
                        f'resource == AgentCore::Gateway::"{gateway.attr_gateway_arn}") '
                        'when { context.input has kind && (context.input.kind == "cert" || context.input.kind == "host") '
                        '&& context.input has summary && context.input.summary != "" };'
                    )
                )
            )).node.add_dependency(gw_target)

        agent_img = ecr_assets.DockerImageAsset(self, "AgentImage",
            directory=str(ROOT / "agent"), platform=ecr_assets.Platform.LINUX_ARM64,
            exclude=["__pycache__", "gateway_lambda.py"])
        runtime_role = iam.Role(self, "AgentRuntimeRole",
            assumed_by=iam.ServicePrincipal("bedrock-agentcore.amazonaws.com"))
        agent_img.repository.grant_pull(runtime_role)
        runtime_policy = iam.Policy(self, "AgentRuntimePolicy", roles=[runtime_role], statements=[
            iam.PolicyStatement(actions=["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"], resources=["*"]),
            iam.PolicyStatement(actions=["bedrock-agentcore:InvokeGateway"], resources=[gateway.attr_gateway_arn]),
            iam.PolicyStatement(actions=["ecr:GetAuthorizationToken"], resources=["*"]),
            iam.PolicyStatement(actions=["ecr:BatchCheckLayerAvailability", "ecr:GetDownloadUrlForLayer", "ecr:BatchGetImage"],
                                resources=[agent_img.repository.repository_arn]),
            iam.PolicyStatement(actions=["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents",
                                         "logs:DescribeLogGroups", "logs:DescribeLogStreams",
                                         "logs:PutResourcePolicy", "logs:DescribeResourcePolicies"], resources=["*"]),
            iam.PolicyStatement(actions=["xray:PutTraceSegments", "xray:PutTelemetryRecords",
                                         "xray:GetSamplingRules", "xray:GetSamplingTargets"], resources=["*"]),
        ])
        runtime = ac.CfnRuntime(self, "AgentRuntime",
            agent_runtime_name=f"{ac_prefix}_investigator",
            role_arn=runtime_role.role_arn,
            agent_runtime_artifact=ac.CfnRuntime.AgentRuntimeArtifactProperty(
                container_configuration=ac.CfnRuntime.ContainerConfigurationProperty(container_uri=agent_img.image_uri)),
            network_configuration=ac.CfnRuntime.NetworkConfigurationProperty(network_mode="PUBLIC"),
            environment_variables={
                "MODEL_ID": agent_model_id,
                "GATEWAY_URL": gateway.attr_gateway_url,
                "AWS_REGION": self.region,
                "TABLE": table.table_name,
            })
        runtime.node.add_dependency(runtime_policy)
        runtime.node.add_dependency(gw_target)

        cdk.CfnOutput(self, "Url", value=origin)
        cdk.CfnOutput(self, "ApiUrl", value=api.url)
        cdk.CfnOutput(self, "UploadBucket", value=uploads.bucket_name)
        cdk.CfnOutput(self, "SamplesBucket", value=samples.bucket_name)
        cdk.CfnOutput(self, "SampleIngestFn", value=ingest.function_name)
        cdk.CfnOutput(self, "AnalyzeFn", value=analyze.function_name)
        cdk.CfnOutput(self, "GuardDutyPlanId", value=gd_plan.attr_malware_protection_plan_id)
        cdk.CfnOutput(self, "AgentRuntimeArn", value=runtime.attr_agent_runtime_arn)
        cdk.CfnOutput(self, "AgentGatewayUrl", value=gateway.attr_gateway_url)
        cdk.CfnOutput(self, "AgentGatewayId", value=gateway.attr_gateway_identifier)
        cdk.CfnOutput(self, "PolicyEngineId", value=policy_engine.attr_policy_engine_id)
        cdk.CfnOutput(self, "TableName", value=table.table_name)
        cdk.CfnOutput(self, "AlertsTopicArn", value=alerts_topic.topic_arn)
        cdk.CfnOutput(self, "DashboardName", value=dashboard.dashboard_name)
        cdk.CfnOutput(self, "ScanQueueUrl", value=scan_queue.queue_url)
        cdk.CfnOutput(self, "ScanDlqUrl", value=dlq.queue_url)
        cdk.CfnOutput(self, "ApprovalMachineArn", value=approval_machine.state_machine_arn)
        cdk.CfnOutput(self, "ChainEventsHttp", value=chain_api.attr_dns_http)
        cdk.CfnOutput(self, "SpreadStreamName", value=spread_stream.stream_name)
        cdk.CfnOutput(self, "CanaryName", value=canary_name)

app = cdk.App()
cdk.Tags.of(app).add("Project", "ShagunCheck")
cdk.Tags.of(app).add("Event", "WinterHacks2026")
Shagun(app, "Shagun-" + (app.node.try_get_context("env") or "dev"))
app.synth()
