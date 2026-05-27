import { resolveKnowledgeBackendBase, resolveKnowledgeFetchError } from '../../_backend'

export default defineEventHandler(async (event) => {
  const apiBase = resolveKnowledgeBackendBase()
  const documentId = getRouterParam(event, 'id')

  if (!documentId) {
    throw createError({
      statusCode: 400,
      statusMessage: 'document id is required',
    })
  }

  try {
    return await $fetch(`${apiBase}/knowledge/documents/${documentId}/parse`, {
      method: 'POST',
    })
  } catch (error) {
    throw createError({
      statusCode: 502,
      statusMessage: resolveKnowledgeFetchError(error, 'Failed to parse knowledge document.'),
    })
  }
})
