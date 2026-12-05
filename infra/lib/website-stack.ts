import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { CfnOutput, Duration, RemovalPolicy, Stack, type StackProps } from 'aws-cdk-lib'
import type { ICertificate } from 'aws-cdk-lib/aws-certificatemanager'
import {
  AllowedMethods,
  CachePolicy,
  Distribution,
  Function as CloudFrontFunction,
  FunctionCode,
  FunctionEventType,
  FunctionRuntime,
  HttpVersion,
  PriceClass,
  ResponseHeadersPolicy,
  SecurityPolicyProtocol,
  ViewerProtocolPolicy,
} from 'aws-cdk-lib/aws-cloudfront'
import { S3BucketOrigin } from 'aws-cdk-lib/aws-cloudfront-origins'
import { Rule, Schedule } from 'aws-cdk-lib/aws-events'
import { LambdaFunction } from 'aws-cdk-lib/aws-events-targets'
import { Architecture, Code, Function as LambdaFn, Runtime } from 'aws-cdk-lib/aws-lambda'
import { LogGroup, RetentionDays } from 'aws-cdk-lib/aws-logs'
import { BlockPublicAccess, Bucket, BucketEncryption, ObjectOwnership } from 'aws-cdk-lib/aws-s3'
import type { Construct } from 'constructs'

const here = path.dirname(fileURLToPath(import.meta.url))
const WEBSITE = path.join(here, '../../website')
const CF_FUNCTIONS = path.join(WEBSITE, 'tools/cloudfront')
const PUBLISH_CODE = path.join(WEBSITE, 'publish')

export interface WebsiteStackProps extends StackProps {
  /** Apex of the marketing site (catchlineapp.com). www.<apex> 301s to it (cf-rewrite.js). */
  siteDomain: string
  /** Covers siteDomain and www.siteDomain (WebsiteCertStack). */
  certificate: ICertificate
}

/**
 * catchlineapp.com, hosted the way CouchShip's site is: a private S3 bucket that
 * only CloudFront (OAC) can read, CloudFront with an ACM certificate, DNS at
 * Cloudflare (DNS only, no proxy), plus the daily publish Lambda (plan.md 0.4, 3.2).
 *
 * Buckets:
 *  - site:   what CloudFront serves. Written by website/deploy.sh and the daily publish.
 *  - logs:   CloudFront access logs, kept 13 months.
 *  - source: the site source bundle deploy.sh uploads for the daily publish
 *            (source/site-source.tar.gz), its IndexNow memory (state/indexnow.json)
 *            and one line per run (state/runs.jsonl).
 * Nothing here is public; the site is only reachable through CloudFront.
 */
export class WebsiteStack extends Stack {
  constructor(scope: Construct, id: string, props: WebsiteStackProps) {
    super(scope, id, props)

    const siteUrl = `https://${props.siteDomain}`
    const privateBucket = {
      blockPublicAccess: BlockPublicAccess.BLOCK_ALL,
      encryption: BucketEncryption.S3_MANAGED,
      enforceSSL: true,
      removalPolicy: RemovalPolicy.RETAIN,
    }

    const siteBucket = new Bucket(this, 'SiteBucket', {
      ...privateBucket,
      bucketName: `catchline-website-${this.account}`,
    })

    // CloudFront standard logs are delivered with an ACL, so this bucket needs
    // ACLs on (OBJECT_WRITER); public access stays blocked. SSE-S3 only: the
    // log delivery can't write to a KMS-encrypted bucket.
    const logBucket = new Bucket(this, 'LogBucket', {
      ...privateBucket,
      bucketName: `catchline-website-logs-${this.account}`,
      objectOwnership: ObjectOwnership.OBJECT_WRITER,
      lifecycleRules: [{ id: 'expire-after-13-months', expiration: Duration.days(396) }],
    })

    const sourceBucket = new Bucket(this, 'SourceBucket', {
      ...privateBucket,
      bucketName: `catchline-website-src-${this.account}`,
      versioned: true,
      lifecycleRules: [{ id: 'old-versions', noncurrentVersionExpiration: Duration.days(90) }],
    })

    // --- CloudFront functions (website/tools/cloudfront/README.md) ---
    const rewrite = new CloudFrontFunction(this, 'RewriteFunction', {
      functionName: 'catchline-website-rewrite',
      comment: 'catchlineapp.com: www -> apex, clean URLs, trailing slashes, .html redirects, scanner 404s',
      runtime: FunctionRuntime.JS_2_0,
      code: FunctionCode.fromFile({ filePath: path.join(CF_FUNCTIONS, 'cf-rewrite.js') }),
    })
    const headers = new CloudFrontFunction(this, 'HeadersFunction', {
      functionName: 'catchline-website-headers',
      comment: 'catchlineapp.com: Link rel=canonical on every .md',
      runtime: FunctionRuntime.JS_2_0,
      code: FunctionCode.fromFile({ filePath: path.join(CF_FUNCTIONS, 'cf-headers.js') }),
    })

    // Cache-Control comes from the objects (deploy.sh / daily_publish.py set it
    // per file type); CACHING_OPTIMIZED honours it at the edge, compresses
    // (gzip + brotli) and ignores query strings, cookies and headers.
    const distribution = new Distribution(this, 'Distribution', {
      comment: 'catchlineapp.com website',
      domainNames: [props.siteDomain, `www.${props.siteDomain}`],
      certificate: props.certificate,
      minimumProtocolVersion: SecurityPolicyProtocol.TLS_V1_2_2021,
      defaultRootObject: 'index.html',
      httpVersion: HttpVersion.HTTP2_AND_3,
      priceClass: PriceClass.PRICE_CLASS_ALL,
      defaultBehavior: {
        origin: S3BucketOrigin.withOriginAccessControl(siteBucket),
        viewerProtocolPolicy: ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
        allowedMethods: AllowedMethods.ALLOW_GET_HEAD,
        cachePolicy: CachePolicy.CACHING_OPTIMIZED,
        responseHeadersPolicy: ResponseHeadersPolicy.SECURITY_HEADERS,
        compress: true,
        functionAssociations: [
          { function: rewrite, eventType: FunctionEventType.VIEWER_REQUEST },
          { function: headers, eventType: FunctionEventType.VIEWER_RESPONSE },
        ],
      },
      // The bucket has no ListBucket grant, so a missing key comes back as 403.
      // Both become the site's own 404 page with a real 404 status.
      errorResponses: [403, 404].map((httpStatus) => ({
        httpStatus,
        responseHttpStatus: 404,
        responsePagePath: '/404.html',
        ttl: Duration.minutes(5),
      })),
      enableLogging: true,
      logBucket,
      logFilePrefix: 'cloudfront/',
      logIncludesCookies: false,
    })

    // --- Daily publish (website/publish/daily_publish.py) ---
    const publishLogs = new LogGroup(this, 'DailyPublishLogs', {
      logGroupName: '/aws/lambda/catchline-website-daily-publish',
      retention: RetentionDays.ONE_YEAR,
      removalPolicy: RemovalPolicy.DESTROY,
    })
    const publish = new LambdaFn(this, 'DailyPublishFunction', {
      functionName: 'catchline-website-daily-publish',
      description: 'Rebuild catchlineapp.com for today (US Eastern), upload what changed, invalidate, check, IndexNow',
      runtime: Runtime.PYTHON_3_13,
      architecture: Architecture.ARM_64,
      handler: 'daily_publish.handler',
      code: Code.fromAsset(PUBLISH_CODE, { exclude: ['test_*.py', '__pycache__', '*.pyc', 'README.md'] }),
      memorySize: 1024,
      timeout: Duration.minutes(10),
      logGroup: publishLogs,
      environment: {
        SITE_BUCKET: siteBucket.bucketName,
        SOURCE_BUCKET: sourceBucket.bucketName,
        DISTRIBUTION_ID: distribution.distributionId,
        SITE_URL: siteUrl,
      },
    })
    siteBucket.grantRead(publish)
    siteBucket.grantPut(publish)
    sourceBucket.grantReadWrite(publish)
    distribution.grantCreateInvalidation(publish)
    distribution.grant(publish, 'cloudfront:GetInvalidation')

    // Every weekday 14:30 UTC (09:30 EST / 10:30 EDT). No retries: a failed run
    // is in state/runs.jsonl and the logs; the next weekday catches up anyway.
    new Rule(this, 'DailyPublishSchedule', {
      ruleName: 'catchline-website-daily-publish',
      description: 'catchlineapp.com daily publish, weekdays 14:30 UTC',
      schedule: Schedule.cron({ minute: '30', hour: '14', weekDay: 'MON-FRI' }),
      targets: [new LambdaFunction(publish, { retryAttempts: 0 })],
    })

    new CfnOutput(this, 'SiteUrl', { value: siteUrl })
    new CfnOutput(this, 'DistributionDomainName', {
      value: distribution.distributionDomainName,
      description: `Cloudflare (DNS only): CNAME ${props.siteDomain} and www -> this value`,
    })
    new CfnOutput(this, 'DistributionId', { value: distribution.distributionId })
    new CfnOutput(this, 'SiteBucketName', { value: siteBucket.bucketName })
    new CfnOutput(this, 'LogBucketName', { value: logBucket.bucketName })
    new CfnOutput(this, 'SourceBucketName', { value: sourceBucket.bucketName })
    new CfnOutput(this, 'DailyPublishFunctionName', { value: publish.functionName })
  }
}
