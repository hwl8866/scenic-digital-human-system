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

  const body = await readBody(event)

  try {
    return await $fetch(`${apiBase}/knowledge/items/${itemId}/offline`, {
      method: 'POST',
      body,
    })
  } catch (error) {
    throw createError({
      statusCode: 502,
      statusMessage: resolveKnowledgeFetchError(error, 'Failed to offline knowledge item.'),
    })
  }
})
