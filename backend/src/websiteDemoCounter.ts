// DynamoDB daily counters for the website demo (websiteDemo.ts). One item per counter:
// { pk: 'ip#<hmac>#<day>' | 'site#<day>', n: <count>, ttl: <epoch seconds> }; TTL deletes old days.
import { ConditionalCheckFailedException } from '@aws-sdk/client-dynamodb'
import { UpdateCommand } from '@aws-sdk/lib-dynamodb'
import type { Counter } from './websiteDemo.ts'

/** Anything with the document client's send() (a fake one in the tests). */
export interface Sender {
  send(command: UpdateCommand): Promise<{ Attributes?: Record<string, unknown> }>
}

export function dynamoCounter(db: Sender, table: string): Counter {
  return {
    async take(key, limit, expiresAt) {
      if (limit <= 0) return null // switched off (attribute_not_exists would let the first one through)
      try {
        const out = await db.send(
          new UpdateCommand({
            TableName: table,
            Key: { pk: key },
            UpdateExpression: 'ADD #n :one SET #ttl = if_not_exists(#ttl, :ttl)',
            ConditionExpression: 'attribute_not_exists(#n) OR #n < :limit',
            ExpressionAttributeNames: { '#n': 'n', '#ttl': 'ttl' },
            ExpressionAttributeValues: { ':one': 1, ':limit': limit, ':ttl': expiresAt },
            ReturnValues: 'UPDATED_NEW',
          }),
        )
        return Number(out.Attributes?.n)
      } catch (err) {
        if (err instanceof ConditionalCheckFailedException) return null
        throw err
      }
    },
    async release(key) {
      try {
        await db.send(
          new UpdateCommand({
            TableName: table,
            Key: { pk: key },
            UpdateExpression: 'ADD #n :minus',
            ConditionExpression: '#n > :zero',
            ExpressionAttributeNames: { '#n': 'n' },
            ExpressionAttributeValues: { ':minus': -1, ':zero': 0 },
          }),
        )
      } catch (err) {
        if (!(err instanceof ConditionalCheckFailedException)) throw err
      }
    },
  }
}
