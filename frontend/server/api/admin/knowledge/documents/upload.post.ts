import { resolveKnowledgeBackendBase, resolveKnowledgeFetchError } from '../_backend'

export default defineEventHandler(async (event) => {
  const apiBase = resolveKnowledgeBackendBase()
  const multipart = await readMultipartFormData(event)

  if (!multipart) {
    throw createError({
      statusCode: 400,
      statusMessage: 'multipart form data is required',
    })
  }

  const body = new FormData()

  for (const part of multipart) {
    if (!part.name) {
      continue
    }

    if (part.filename) {
      body.append(
        part.name,
        new Blob([part.data], { type: part.type || 'application/octet-stream' }),
        part.filename,
      )
    } else {
      body.append(part.name, part.data.toString('utf-8'))
    }
  }

  try {
    return await $fetch(`${apiBase}/knowledge/documents/upload`, {
      method: 'POST',
      body,
    })
  } catch (error) {
    throw createError({
      statusCode: 502,
      statusMessage: resolveKnowledgeFetchError(error, 'Failed to upload knowledge document.'),
    })
  }
})
