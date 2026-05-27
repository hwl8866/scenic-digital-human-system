import { getKnowledgePreviews } from '../../../utils/admin-knowledge'

export default defineEventHandler(async () => {
  return getKnowledgePreviews()
})

