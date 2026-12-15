export interface Operation {
  path: string
  method: string
  title: string
  description: string
  parameters: any[]
  body: any
  bodyRequired: boolean
}

export function resolveSchema(schema: any, root: any): any {
  if (!schema) return {}

  if (schema.$ref) {
    const resolved = schema.$ref
      .replace(/^#\//, '')
      .split('/')
      .reduce((value: any, key: string) => value?.[key], root)

    return resolved || {}
  }

  if (schema.anyOf) {
    const selected = schema.anyOf.find((x: any) => x.type !== 'null')
    return {
      ...schema,
      ...resolveSchema(selected, root),
    }
  }

  return schema
}

export function getOperations(root: any): Operation[] {
  const operations: Operation[] = []

  for (const [path, methods] of Object.entries(root?.paths || {})) {
    const pathItem = methods as any

    for (const method of ['get', 'post', 'patch', 'put', 'delete']) {
      const operation = pathItem[method]
      if (!operation) continue

      operations.push({
        path,
        method,
        title: operation.summary || `${method.toUpperCase()} ${path}`,
        description: operation.description || '',
        parameters: [
          ...(pathItem.parameters || []),
          ...(operation.parameters || []),
        ].map((p: any) => resolveSchema(p, root)),
        body: resolveSchema(
          operation.requestBody?.content?.['application/json']?.schema,
          root
        ),
        bodyRequired: operation.requestBody?.required === true,
      })
    }
  }

  return operations
}

export function parseValue(value: string, schema: any): any {
  if (schema.type === 'number' || schema.type === 'integer') {
    const parsed = Number(value)

    if (!Number.isFinite(parsed)) {
      throw new Error('Invalid numeric value')
    }

    if (schema.type === 'integer' && !Number.isInteger(parsed)) {
      throw new Error('Expected an integer')
    }

    return parsed
  }

  if (schema.type === 'boolean') return value === 'true'

  if (schema.type === 'object' || schema.type === 'array') {
    return JSON.parse(value)
  }

  return value
}