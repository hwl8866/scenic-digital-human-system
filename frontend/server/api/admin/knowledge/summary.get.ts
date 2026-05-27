import { getKnowledgeSummary } from '../../../utils/admin-knowledge'

export default defineEventHandler(async () => {
  return getKnowledgeSummary()
})

