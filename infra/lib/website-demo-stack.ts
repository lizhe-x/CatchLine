import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { CfnOutput, Duration, RemovalPolicy, Stack, type StackProps } from 'aws-cdk-lib'
import { AttributeType, BillingMode, Table } from 'aws-cdk-lib/aws-dynamodb'
import { Effect, PolicyStatement, Role, ServicePrincipal } from 'aws-cdk-lib/aws-iam'
import { Architecture, FunctionUrlAuthType, HttpMethod, Runtime } from 'aws-cdk-lib/aws-lambda'
import { NodejsFunction, OutputFormat } from 'aws-cdk-lib/aws-lambda-nodejs'
import { LogGroup, RetentionDays } from 'aws-cdk-lib/aws-logs'
import type { Construct } from 'constructs'

const here = path.dirname(fileURLToPath(import.meta.url))
const backendSrc = (file: string) => path.join(here, '../../backend/src', file)

/** infra/cdk.json "catchline:websiteDemo". */
export interface WebsiteDemoSettings {
  /** The only origin allowed to call the endpoint (CORS and an Origin check in the handler). */
  allowedOrigin: string
  /** Hostname Turnstile must report for the token (siteverify `hostname`). */
  turnstileHostname: string
  /** SecureString with the Turnstile secret key; created by hand, never in code or CDK. */
  turnstileSecretParameter: string
  /** Tries per IP per UTC day. */
  perIpDaily: number
  /** Tries for the whole site per UTC day. Daily speech ceiling = siteDaily x maxSeconds. */
  siteDaily: number
  /** Soniox cuts the stream after this many seconds. */
  maxSeconds: number
  /** The temporary key must open its stream within this many seconds. */
  keyExpiresSeconds: number
}

export interface WebsiteDemoStackProps extends StackProps {
  settings: WebsiteDemoSettings
  /** SSM name of the long-lived Soniox key (same parameter the app uses). */
  sonioxKeyParameterName: string
}

/**
 * The "Try it" block on catchlineapp.com (website/README.md, 试用功能): a Lambda Function URL
 * that checks a Turnstile token and daily counts, then hands out one Soniox temporary key for a
 * 15-second stream. The browser then talks to Soniox directly; no audio passes through AWS.
 *
 * Separate from CatchlineApp and CatchlineWebsite, deployed on its own:
 *   npx cdk deploy CatchlineWebsiteDemo --exclusively --profile catchline
 */
export class WebsiteDemoStack extends Stack {
  constructor(scope: Construct, id: string, props: WebsiteDemoStackProps) {
    super(scope, id, props)
    const s = props.settings
    const { region, account } = Stack.of(this)
    const paramArn = (name: string) => `arn:aws:ssm:${region}:${account}:parameter/${name.replace(/^\//, '')}`

    // Daily counters only (ip#<hmac>#<day>, site#<day>); TTL removes them after two days.
    const table = new Table(this, 'CounterTable', {
      tableName: 'catchline-website-demo',
      partitionKey: { name: 'pk', type: AttributeType.STRING },
      billingMode: BillingMode.PAY_PER_REQUEST,
      timeToLiveAttribute: 'ttl',
      removalPolicy: RemovalPolicy.DESTROY,
    })

    const logGroup = new LogGroup(this, 'DemoLogs', {
      logGroupName: '/aws/lambda/catchline-website-demo',
      retention: RetentionDays.THREE_MONTHS,
      removalPolicy: RemovalPolicy.DESTROY,
    })
    // Hand-written role like api.ts: its own log group, the two parameters, SSM-mediated decrypt, the table.
    const role = new Role(this, 'DemoRole', {
      assumedBy: new ServicePrincipal('lambda.amazonaws.com'),
      description: 'catchline website demo: Turnstile check, daily counts, Soniox temporary key',
    })
    role.addToPolicy(
      new PolicyStatement({ actions: ['logs:CreateLogStream', 'logs:PutLogEvents'], resources: [logGroup.logGroupArn] }),
    )
    role.addToPolicy(
      new PolicyStatement({
        actions: ['ssm:GetParameter'],
        resources: [paramArn(props.sonioxKeyParameterName), paramArn(s.turnstileSecretParameter)],
      }),
    )
    role.addToPolicy(
      new PolicyStatement({
        effect: Effect.ALLOW,
        actions: ['kms:Decrypt'],
        resources: [`arn:aws:kms:${region}:${account}:key/*`],
        conditions: { StringEquals: { 'kms:ViaService': `ssm.${region}.amazonaws.com` } },
      }),
    )
    role.addToPolicy(new PolicyStatement({ actions: ['dynamodb:UpdateItem'], resources: [table.tableArn] }))

    const fn = new NodejsFunction(this, 'DemoFunction', {
      functionName: 'catchline-website-demo',
      entry: backendSrc('websiteDemoHandler.ts'),
      handler: 'handler',
      description: `catchlineapp.com Try it: Turnstile + daily limits, then a ${s.maxSeconds} s Soniox temporary key`,
      runtime: Runtime.NODEJS_24_X,
      architecture: Architecture.ARM_64,
      memorySize: 256,
      timeout: Duration.seconds(15),
      role,
      logGroup,
      environment: {
        NODE_OPTIONS: '--no-deprecation',
        TABLE_NAME: table.tableName,
        SONIOX_KEY_PARAMETER: props.sonioxKeyParameterName,
        TURNSTILE_SECRET_PARAMETER: s.turnstileSecretParameter,
        TURNSTILE_HOSTNAME: s.turnstileHostname,
        ALLOWED_ORIGIN: s.allowedOrigin,
        PER_IP_DAILY: String(s.perIpDaily),
        SITE_DAILY: String(s.siteDaily),
        MAX_SECONDS: String(s.maxSeconds),
        KEY_EXPIRES_SECONDS: String(s.keyExpiresSeconds),
      },
      bundling: {
        format: OutputFormat.ESM,
        minify: true,
        sourceMap: true,
        target: 'node24',
        externalModules: ['@aws-sdk/*'],
      },
    })

    // Public URL; CORS lets only the website call it from a browser. Preflight is answered by AWS.
    const url = fn.addFunctionUrl({
      authType: FunctionUrlAuthType.NONE,
      cors: {
        allowedOrigins: [s.allowedOrigin],
        allowedMethods: [HttpMethod.POST],
        allowedHeaders: ['content-type'],
        maxAge: Duration.hours(1),
      },
    })

    new CfnOutput(this, 'DemoApiUrl', {
      value: url.url,
      description: 'Put this in website/tools/build_site.py DEMO_API',
    })
    new CfnOutput(this, 'DailySpeechCeilingMinutes', {
      value: String((s.siteDaily * s.maxSeconds) / 60),
      description: `At most ${s.siteDaily} tries x ${s.maxSeconds} s of recognition per UTC day`,
    })
    new CfnOutput(this, 'CounterTableName', { value: table.tableName })
    new CfnOutput(this, 'DemoFunctionName', { value: fn.functionName })
  }
}
