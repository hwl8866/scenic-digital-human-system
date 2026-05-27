import { resolveKnowledgeBackendBase, resolveKnowledgeFetchError } from '../../_backend'

export default defineEventHandler(async (event) => {
  const apiBase = resolveKnowledgeBackendBase()
  const candidateId = getRouterParam(event, 'id')

  if (!candidateId) {
    throw createError({
      statusCode: 400,
      statusMessage: 'candidate id is required',
    })
  }

  const body = await readBody(event)

  try {
    return await $fetch(`${apiBase}/knowledge/candidates/${candidateId}/publish`, {
      method: 'POST',
      body,
    })
  } catch (error) {
    throw createError({
      statusCode: 502,
      statusMessage: resolveKnowledgeFetchError(error, 'Failed to publish knowledge candidate.'),
    })
  }
})
