import { CfnOutput, Stack, type StackProps } from 'aws-cdk-lib'
import { Certificate, CertificateValidation, type ICertificate } from 'aws-cdk-lib/aws-certificatemanager'
import type { Construct } from 'constructs'

interface WebsiteCertStackProps extends StackProps {
  /** Apex of the marketing site, e.g. catchlineapp.com. www.<apex> is added as a second name. */
  siteDomain: string
}

/**
 * ACM certificate for the marketing site (catchlineapp.com + www). Same pattern
 * as CertStack: the zone is on Cloudflare DNS, not Route 53, so the first deploy
 * blocks until the validation CNAMEs are added there by hand (DNS only, grey
 * cloud). Keep those records afterwards: ACM renews with them. Once issued this
 * stack never changes, so website deploys don't wait on it.
 */
export class WebsiteCertStack extends Stack {
  readonly certificate: ICertificate

  constructor(scope: Construct, id: string, props: WebsiteCertStackProps) {
    super(scope, id, props)

    const certificate = new Certificate(this, 'WebsiteCertificate', {
      domainName: props.siteDomain,
      subjectAlternativeNames: [`www.${props.siteDomain}`],
      validation: CertificateValidation.fromDns(),
    })
    this.certificate = certificate

    new CfnOutput(this, 'CertificateArn', { value: certificate.certificateArn })
  }
}
