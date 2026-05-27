import { getQuery } from 'h3'
import { getKnowledgeDocumentList } from '../../../utils/admin-knowledge'

export default defineEventHandler(async (event) => {
  const query = getQuery(event)
  const limit = Number(query.limit ?? 30)

  return getKnowledgeDocumentList(Number.isFinite(limit) ? limit : 30)
})

