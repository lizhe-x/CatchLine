#!/usr/bin/env node
import { existsSync } from 'node:fs'
import { App, Tags } from 'aws-cdk-lib'
import { CertStack } from '../lib/cert-stack.ts'
import { AppStack } from '../lib/app-stack.ts'
import { WebsiteCertStack } from '../lib/website-cert-stack.ts'
import { WebsiteStack } from '../lib/website-stack.ts'
import { WebsiteDemoStack, type WebsiteDemoSettings } from '../lib/website-demo-stack.ts'
import type { AppStoreProps } from '../lib/api.ts'

const app = new App()
const ctx = <T>(key: string): T => app.node.getContext(`catchline:${key}`) as T

const domainName = ctx<string>('domainName')
const costTag = { key: 'project', value: 'catchline' }

// Everything lives in us-east-1: CloudFront requires its ACM certificate
// there, and keeping one region avoids cross-region references.
const env = { account: process.env.CDK_DEFAULT_ACCOUNT, region: 'us-east-1' }

const cert = new CertStack(app, 'CatchlineCert', { env, domainName })

// AppStack uploads web/dist, so it can only be built after `npm run build -w web`
// (npm run deploy does that). Without web/dist it is left out, so the website
// stacks below still synth and deploy on their own; `cdk deploy CatchlineApp`
// then fails with "no stack found" instead of deploying something half-built.
const webDist = new URL('../../web/dist', import.meta.url)
if (existsSync(webDist)) {
  new AppStack(app, 'CatchlineApp', {
    env,
    domainName,
    certificate: cert.certificate,
    cognitoDomainPrefix: ctx('cognitoDomainPrefix'),
    iosUrlScheme: ctx('iosUrlScheme'),
    selfSignUp: ctx('selfSignUp'),
    sonioxKeyParameterName: ctx('sonioxKeyParameter'),
    alarmEmail: ctx('alarmEmail'),
    monthlyBudgetUsd: ctx('monthlyBudgetUsd'),
    appStore: ctx<AppStoreProps>('appStore'),
    costTag,
  })
} else {
  console.warn('web/dist not built: CatchlineApp left out of this synth (npm run build -w web to include it)')
}

// Marketing site catchlineapp.com (docs/marketing/plan.md 0.4, 3.2). Separate
// from CatchlineCert/CatchlineApp; deploy only these two, by name:
//   npx cdk deploy CatchlineWebsiteCert CatchlineWebsite --exclusively --profile catchline
const siteDomain = (app.node.tryGetContext('catchline:siteDomain') as string | undefined) ?? 'catchlineapp.com'
const websiteCert = new WebsiteCertStack(app, 'CatchlineWebsiteCert', { env, siteDomain })
new WebsiteStack(app, 'CatchlineWebsite', { env, siteDomain, certificate: websiteCert.certificate })

// "Try it" on the website's home page (website/README.md, 试用功能). Its own stack, deployed by name:
//   npx cdk deploy CatchlineWebsiteDemo --exclusively --profile catchline
new WebsiteDemoStack(app, 'CatchlineWebsiteDemo', {
  env,
  settings: ctx<WebsiteDemoSettings>('websiteDemo'),
  sonioxKeyParameterName: ctx('sonioxKeyParameter'),
})

// Every taggable resource gets project=catchline (drives the cost budget).
Tags.of(app).add(costTag.key, costTag.value)
