import { getQuery } from 'h3'
import { getKnowledgePublishedItems } from '../../../utils/admin-knowledge'

export default defineEventHandler(async (event) => {
  const query = getQuery(event)
  const limit = Number(query.limit ?? 10)
  const offset = Number(query.offset ?? 0)

  return getKnowledgePublishedItems({
    status: query.status ? String(query.status) : 'published',
    type: query.type ? String(query.type) : (query.item_type ? String(query.item_type) : undefined),
    limit: Number.isFinite(limit) ? limit : 10,
    offset: Number.isFinite(offset) ? offset : 0,
  })
})
