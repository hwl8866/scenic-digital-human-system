import { getKnowledgeCoverage } from '../../../utils/admin-knowledge'

export default defineEventHandler(async () => {
  return getKnowledgeCoverage()
})

