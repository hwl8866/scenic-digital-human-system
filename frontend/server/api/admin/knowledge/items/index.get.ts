import { getKnowledgePublishedItems } from '../../../../utils/admin-knowledge'

export default defineEventHandler(async (event) => {
  const query = getQuery(event)
  const limit = Number(query.limit ?? 20)
  const offset = Number(query.offset ?? 0)

  return getKnowledgePublishedItems({
    status: query.status ? String(query.status) : undefined,
    type: query.type ? String(query.type) : (query.item_type ? String(query.item_type) : undefined),
    limit: Number.isFinite(limit) ? limit : 20,
    offset: Number.isFinite(offset) ? offset : 0,
  })
})
