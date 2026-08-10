const http = require('http')
const fs = require('fs')

const BASE = 'http://127.0.0.1:8000/api'
const out = []
const email = `e2e_${Date.now()}@test.com`

function req(method, path, body, token, isForm) {
  return new Promise((resolve, reject) => {
    const data = body && !isForm ? JSON.stringify(body) : body
    const headers = {}
    if (!isForm) headers['Content-Type'] = 'application/json'
    if (token) headers['Authorization'] = `Bearer ${token}`
    const r = http.request(BASE + path, { method, headers }, (res) => {
      let d = ''
      res.on('data', (c) => (d += c))
      res.on('end', () => {
        let parsed = null
        try { parsed = JSON.parse(d) } catch { parsed = d }
        resolve({ status: res.statusCode, data: parsed })
      })
    })
    r.on('error', reject)
    if (data) r.write(data)
    r.end()
  })
}

async function check(name, fn) {
  try {
    const result = await fn()
    const ok = result.status >= 200 && result.status < 300
    out.push(`${ok ? 'PASS' : 'FAIL'} [${result.status}] ${name}`)
    if (!ok) out.push('  -> ' + JSON.stringify(result.data).slice(0, 300))
    return result
  } catch (e) {
    out.push(`FAIL ${name}: ${e.message}`)
    return null
  }
}

async function main() {
  // 1. Register
  const reg = await check('register', () => req('POST', '/auth/register', { email, password: 'test1234', full_name: 'E2E Tester' }))
  if (!reg) return
  const token = reg.data.access_token

  await check('auth/me', () => req('GET', '/auth/me', null, token))

  // 2. Onboarding with subjects+topics
  await check('users/onboarding', () => req('POST', '/users/onboarding', {
    name: 'E2E Tester', education_level: 'B.Tech', learning_style: 'Visual',
    target_score: 85, exam_date: '2026-12-31', daily_study_minutes: 120,
    goals: 'Pass final exams',
    subjects: [{ name: 'Python', skill_level: 'Beginner', topics: [{ name: 'Loops' }, { name: 'Recursion' }] }],
  }, token))

  // 3. Dashboard
  const dash = await check('dashboard', () => req('GET', '/dashboard', null, token))

  // 4. Generate + submit quiz
  const subjects = (await check('users/subjects', () => req('GET', '/users/subjects', null, token))).data
  const quiz = await check('quiz generate', () => req('POST', '/quizzes/generate', {
    source: 'subject', subject_id: subjects[0].id, question_count: 3, difficulty: 'Medium', question_type: 'MCQ', duration_minutes: 10,
  }, token))
  if (quiz && quiz.data && quiz.data.id) {
    const qs = quiz.data.questions
    const answers = qs.map((q) => ({ question_id: q.id, answer: q.options[0] }))
    await check('quiz submit', () => req('POST', `/quizzes/${quiz.data.id}/submit`, { answers, time_taken_seconds: 20 }, token))
    await check('quiz get (with answers)', () => req('GET', `/quizzes/${quiz.data.id}`, null, token))
  }

  // 5. Flashcard generation from mistakes + review
  const fc = await check('flashcards from mistakes', () => req('POST', '/flashcards/generate-from-mistakes', {}, token))
  if (fc && Array.isArray(fc.data) && fc.data.length) {
    await check('flashcard review', () => req('POST', `/flashcards/${fc.data[0].id}/review`, { rating: 'good' }, token))
  }
  await check('flashcards due', () => req('GET', '/flashcards/due', null, token))

  // 6. Planner
  const plan = await check('plan generate', () => req('POST', '/planner/generate', { days: 3, daily_minutes: 60 }, token))
  if (plan && plan.data && plan.data.tasks.length) {
    await check('task complete', () => req('PATCH', `/planner/tasks/${plan.data.tasks[0].id}`, { status: 'completed' }, token))
  }
  await check('planner list', () => req('GET', '/planner', null, token))
  await check('planner active', () => req('GET', '/planner/active', null, token))

  // 7. Study session
  await check('timer session', () => req('POST', '/timer/sessions', { subject_id: subjects[0].id, topic: 'Loops', mode: 'pomodoro', duration_minutes: 25 }, token))

  // 8. Analytics & achievements
  await check('progress', () => req('GET', '/progress', null, token))
  await check('weak-topics', () => req('GET', '/weak-topics', null, token))
  await check('achievements', () => req('GET', '/achievements', null, token))
  await check('challenge today', () => req('GET', '/challenge/today', null, token))

  // 9. Tutor conversations + chat + search
  const conv = await check('tutor conversation create', () => req('POST', '/tutor/conversations', {}, token))
  if (conv) {
    await check('tutor chat', () => req('POST', '/tutor/chat', { conversation_id: conv.data.id, message: 'Explain loops in Python with an example', mode: 'examples' }, token))
    await check('tutor history', () => req('GET', '/tutor/conversations', null, token))
  }
  await check('global search', () => req('GET', '/search?q=loop', null, token))

  // 10. Notifications + settings + coding + voice status
  await check('notifications', () => req('GET', '/notifications', null, token))
  await check('notifications unread', () => req('GET', '/notifications/unread-count', null, token))
  await check('settings', () => req('GET', '/users/settings', null, token))
  await check('coding analyze', () => req('POST', '/coding/analyze', { language: 'python', code: 'def f(x):\n    return x*2\n', problem: '', mode: 'explain' }, token))
  await check('voice status', () => req('GET', '/voice/status', null, token))

  // 11. Exam
  await check('exam generate', () => req('POST', '/quizzes/exam', { subject_id: subjects[0].id, question_count: 2, duration_minutes: 5, difficulty: 'Easy' }, token))

  fs.writeFileSync('e2e-results.txt', out.join('\n'), 'utf8')
}

main().catch((e) => {
  out.push('FATAL: ' + e.message)
  fs.writeFileSync('e2e-results.txt', out.join('\n'), 'utf8')
})
