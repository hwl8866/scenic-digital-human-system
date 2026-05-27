import { getQuery } from 'h3'
import { getKnowledgeDocumentStats } from '../../../utils/admin-knowledge'

export default defineEventHandler(async (event) => {
  const query = getQuery(event)
  const ids = String(query.ids ?? '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)

  return getKnowledgeDocumentStats(ids)
})

