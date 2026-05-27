import { resolveKnowledgeBackendBase, resolveKnowledgeFetchError } from './_backend'

export default defineEventHandler(async (event) => {
  const apiBase = resolveKnowledgeBackendBase()
  const body = await readBody(event)

  try {
    return await $fetch(`${apiBase}/knowledge/documents`, {
      method: 'POST',
      body,
    })
  } catch (error) {
    throw createError({
      statusCode: 502,
      statusMessage: resolveKnowledgeFetchError(error, 'Failed to create knowledge document.'),
    })
  }
})
