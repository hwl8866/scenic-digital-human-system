import { getQuery } from 'h3'
import { getKnowledgeCandidates } from '../../../utils/admin-knowledge'

export default defineEventHandler(async (event) => {
  const query = getQuery(event)
  const limit = Number(query.limit ?? 10)
  const offset = Number(query.offset ?? 0)

  return getKnowledgeCandidates({
    status: query.status ? String(query.status) : 'pending',
    type: query.type ? String(query.type) : undefined,
    limit: Number.isFinite(limit) ? limit : 10,
    offset: Number.isFinite(offset) ? offset : 0,
  })
})

