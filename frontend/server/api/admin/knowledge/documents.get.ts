import { getQuery } from 'h3'
import { getKnowledgeDocuments } from '../../../utils/admin-knowledge'

export default defineEventHandler(async (event) => {
  const query = getQuery(event)
  const limit = Number(query.limit ?? 20)

  return getKnowledgeDocuments(Number.isFinite(limit) ? limit : 20)
})

