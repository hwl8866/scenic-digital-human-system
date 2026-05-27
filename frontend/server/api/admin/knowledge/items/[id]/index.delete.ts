import { resolveKnowledgeBackendBase, resolveKnowledgeFetchError } from '../../_backend'

export default defineEventHandler(async (event) => {
  const apiBase = resolveKnowledgeBackendBase()
  const itemId = getRouterParam(event, 'id')

  if (!itemId) {
    throw createError({
      statusCode: 400,
      statusMessage: 'knowledge item id is required',
    })
  }

  try {
    return await $fetch(`${apiBase}/knowledge/items/${itemId}`, {
      method: 'DELETE',
    })
  } catch (error) {
    throw createError({
      statusCode: 502,
      statusMessage: resolveKnowledgeFetchError(error, 'Failed to delete knowledge item.'),
    })
  }
})
