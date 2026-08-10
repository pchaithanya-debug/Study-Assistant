import { useState, FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus, Trash2, GraduationCap, Sparkles } from 'lucide-react'
import { useToast } from '../components/ui/Toast'
import { Button, Input, Select, Field, Card } from '../components/ui/primitives'
import { api, errMsg } from '../lib/api'

interface Subj {
  name: string
  skill_level: string
  topics: string[]
}

const steps = ['Profile', 'Subjects', 'Goals', 'Done']

export default function Onboarding() {
  const nav = useNavigate()
  const { toast } = useToast()
  const [step, setStep] = useState(0)

  const [name, setName] = useState('')
  const [education, setEducation] = useState('B.Tech')
  const [learningStyle, setLearningStyle] = useState('Visual')
  const [targetScore, setTargetScore] = useState(85)
  const [examDate, setExamDate] = useState('')
  const [dailyMinutes, setDailyMinutes] = useState(120)
  const [goals, setGoals] = useState('')
  const [subjects, setSubjects] = useState<Subj[]>([])
  const [loading, setLoading] = useState(false)

  const addSubject = () => setSubjects((s) => [...s, { name: '', skill_level: 'Beginner', topics: [] }])
  const updateSubject = (i: number, patch: Partial<Subj>) =>
    setSubjects((s) => s.map((x, idx) => (idx === i ? { ...x, ...patch } : x)))
  const updateTopic = (i: number, ti: number, v: string) =>
    setSubjects((s) =>
      s.map((x, idx) =>
        idx === i ? { ...x, topics: x.topics.map((t, tdx) => (tdx === ti ? v : t)) } : x,
      ),
    )

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setLoading(true)
    const payload = {
      name,
      education_level: education,
      learning_style: learningStyle,
      target_score: targetScore,
      exam_date: examDate || '',
      daily_study_minutes: dailyMinutes,
      goals,
      subjects: subjects
        .filter((s) => s.name.trim())
        .map((s) => ({
          name: s.name.trim(),
          skill_level: s.skill_level,
          topics: s.topics.filter((t) => t.trim()).map((t) => ({ name: t.trim() })),
        })),
    }
    try {
      await api.post('/users/onboarding', payload)
      toast('Profile saved. Your personalized dashboard is ready!', 'success')
      nav('/dashboard')
    } catch (err) {
      toast(errMsg(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-full flex items-center justify-center p-4 py-10">
      <div className="w-full max-w-2xl">
        <div className="text-center mb-6">
          <div className="inline-flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600 text-white mb-3">
            <GraduationCap className="h-7 w-7" />
          </div>
          <h1 className="text-xl font-bold">Set up your learning profile</h1>
          <p className="text-sm text-slate-400 mt-1">This powers every personalized recommendation.</p>
        </div>

        <div className="flex justify-center gap-2 mb-6">
          {steps.map((s, i) => (
            <div key={s} className={`flex items-center gap-2 text-xs ${i <= step ? 'text-brand-600' : 'text-slate-400'}`}>
              <div className={`flex h-6 w-6 items-center justify-center rounded-full border ${i <= step ? 'border-brand-600 bg-brand-600 text-white' : ''}`}>
                {i + 1}
              </div>
              {s}
              {i < steps.length - 1 && <div className="w-6 h-px bg-slate-300 dark:bg-slate-700" />}
            </div>
          ))}
        </div>

        <form onSubmit={submit} className="space-y-5">
          {step === 0 && (
            <Card title="About you">
              <div className="space-y-4">
                <Field label="Full name">
                  <Input value={name} onChange={(e) => setName(e.target.value)} required placeholder="Alex Johnson" />
                </Field>
                <Field label="Education level">
                  <Select value={education} onChange={(e) => setEducation(e.target.value)}>
                    <option>High School</option>
                    <option>B.Tech / B.E.</option>
                    <option>B.Sc / B.Com / BA</option>
                    <option>M.Tech / M.Sc</option>
                    <option>MBA</option>
                    <option>Self-paced learner</option>
                  </Select>
                </Field>
                <Field label="How do you learn best?">
                  <Select value={learningStyle} onChange={(e) => setLearningStyle(e.target.value)}>
                    <option>Visual</option>
                    <option>Auditory</option>
                    <option>Reading/Writing</option>
                    <option>Kinesthetic</option>
                    <option>Mixed</option>
                  </Select>
                </Field>
                <Button type="button" className="w-full" onClick={() => setStep(1)}>Continue</Button>
              </div>
            </Card>
          )}

          {step === 1 && (
            <Card
              title="Subjects you study"
              action={
                <Button type="button" variant="secondary" onClick={addSubject}>
                  <Plus className="h-4 w-4" /> Add subject
                </Button>
              }
            >
              <div className="space-y-4">
                {subjects.length === 0 && (
                  <p className="text-sm text-slate-400 text-center py-4">Add the subjects you're preparing for.</p>
                )}
                {subjects.map((s, i) => (
                  <div key={i} className="rounded-lg border p-4 space-y-3">
                    <div className="flex gap-2">
                      <Input
                        placeholder="Subject name (e.g. Python)"
                        value={s.name}
                        onChange={(e) => updateSubject(i, { name: e.target.value })}
                        required
                      />
                      <Select
                        className="!w-40"
                        value={s.skill_level}
                        onChange={(e) => updateSubject(i, { skill_level: e.target.value })}
                      >
                        <option>Beginner</option>
                        <option>Intermediate</option>
                        <option>Advanced</option>
                      </Select>
                      <button
                        type="button"
                        onClick={() => setSubjects((x) => x.filter((_, idx) => idx !== i))}
                        className="btn-ghost !px-2 text-red-500"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                    {s.topics.map((t, ti) => (
                      <Input
                        key={ti}
                        className="!w-full sm:!w-1/2"
                        placeholder="Topic (e.g. Recursion)"
                        value={t}
                        onChange={(e) => updateTopic(i, ti, e.target.value)}
                      />
                    ))}
                    <button
                      type="button"
                      className="text-xs text-brand-600 hover:underline"
                      onClick={() => updateSubject(i, { topics: [...s.topics, ''] })}
                    >
                      + Add topic
                    </button>
                  </div>
                ))}
                <div className="flex gap-2">
                  <Button type="button" variant="secondary" className="flex-1" onClick={() => setStep(0)}>Back</Button>
                  <Button type="button" className="flex-1" onClick={() => setStep(2)}>Continue</Button>
                </div>
              </div>
            </Card>
          )}

          {step === 2 && (
            <Card title="Goals & preferences">
              <div className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Target score (%)">
                    <Input type="number" min={0} max={100} value={targetScore} onChange={(e) => setTargetScore(Number(e.target.value))} />
                  </Field>
                  <Field label="Exam date">
                    <Input type="date" value={examDate} onChange={(e) => setExamDate(e.target.value)} />
                  </Field>
                </div>
                <Field label="Daily study time (minutes)">
                  <Input type="number" min={15} max={600} value={dailyMinutes} onChange={(e) => setDailyMinutes(Number(e.target.value))} />
                </Field>
                <Field label="Learning goals" hint="What do you want to achieve?">
                  <Input value={goals} onChange={(e) => setGoals(e.target.value)} placeholder="e.g. Crack my university exams, master Python and ML" />
                </Field>
                <div className="flex gap-2">
                  <Button type="button" variant="secondary" className="flex-1" onClick={() => setStep(1)}>Back</Button>
                  <Button type="submit" className="flex-1" loading={loading}>
                    <Sparkles className="h-4 w-4" /> Build my dashboard
                  </Button>
                </div>
              </div>
            </Card>
          )}
        </form>
      </div>
    </div>
  )
}
