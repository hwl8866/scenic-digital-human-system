Deno.serve(async (req) => {
  const body = await req.json().catch(() => ({}))
  return new Response(JSON.stringify({
    success: true,
    message: 'guide-chat function placeholder',
    body,
  }), {
    headers: { 'Content-Type': 'application/json' },
  })
})
