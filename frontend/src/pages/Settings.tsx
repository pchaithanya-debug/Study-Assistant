import { useEffect, useState, FormEvent } from 'react'
import { User, BookOpen, Settings2, KeyRound, Plus, Trash2, Palette } from 'lucide-react'
import { api, errMsg } from '../lib/api'
import { Button, Card, Field, Input, Select, Textarea, Badge, SkeletonCards } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'
import { useAuth } from '../store/auth'
import { useTheme } from '../store/theme'

interface Profile {
  name: string
  education_level: string
  learning_style: string
  target_score: number
  exam_date: string
  daily_study_minutes: number
  goals: string
}

interface Topic { id: number; subject_id: number; name: string; mastery: number }
interface Subject { id: number; name: string; skill_level: string; color: string; topics: Topic[] }

const COLORS = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#0ea5e9', '#8b5cf6', '#ec4899', '#14b8a6']
const LEVELS = ['Beginner', 'Intermediate', 'Advanced']

export default function Settings() {
  const { toast } = useToast()
  const { setUser, user } = useAuth()
  const { setTheme, resolved } = useTheme()

  const [profile, setProfile] = useState<Profile | null>(null)
  const [subjects, setSubjects] = useState<Subject[] | null>(null)
  const [prefs, setPrefs] = useState({ learning_style: 'Visual', daily_study_minutes: 120, notifications_enabled: true })
  const [pw, setPw] = useState({ current_password: '', new_password: '' })

  const [savingProfile, setSavingProfile] = useState(false)
  const [savingPrefs, setSavingPrefs] = useState(false)
  const [savingPw, setSavingPw] = useState(false)
  const [newSubject, setNewSubject] = useState('')

  const load = () => {
    api.get('/users/profile').then((r) => setProfile(r.data)).catch((e) => toast(errMsg(e), 'error'))
    api.get('/users/subjects').then((r) => setSubjects(r.data)).catch(() => {})
    api.get('/users/settings').then((r) => setPrefs({ learning_style: r.data.learning_style, daily_study_minutes: r.data.daily_study_minutes, notifications_enabled: r.data.notifications_enabled })).catch(() => {})
  }

  useEffect(() => { load() }, [])

  const saveProfile = async (e: FormEvent) => {
    e.preventDefault()
    setSavingProfile(true)
    try {
      await api.patch('/users/profile', profile)
      toast('Profile updated.', 'success')
      const me = await api.get('/auth/me')
      setUser(me.data)
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setSavingProfile(false)
    }
  }

  const savePrefs = async (e: FormEvent) => {
    e.preventDefault()
    setSavingPrefs(true)
    try {
      await api.patch('/users/settings', prefs)
      toast('Preferences saved.', 'success')
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setSavingPrefs(false)
    }
  }

  const savePw = async (e: FormEvent) => {
    e.preventDefault()
    if (pw.new_password.length < 6) return toast('New password must be at least 6 characters', 'error')
    setSavingPw(true)
    try {
      await api.post('/users/change-password', pw)
      toast('Password changed.', 'success')
      setPw({ current_password: '', new_password: '' })
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setSavingPw(false)
    }
  }

  const addSubject = async () => {
    if (!newSubject.trim()) return
    try {
      await api.post('/users/subjects', { name: newSubject.trim(), skill_level: 'Beginner', color: COLORS[subjects?.length || 0] })
      setNewSubject('')
      api.get('/users/subjects').then((r) => setSubjects(r.data))
      toast('Subject added.', 'success')
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  const updateSubject = async (id: number, patch: Record<string, unknown>) => {
    try {
      await api.patch(`/users/subjects/${id}`, patch)
      api.get('/users/subjects').then((r) => setSubjects(r.data))
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  const delSubject = async (id: number) => {
    if (!window.confirm('Delete this subject and its topics?')) return
    try {
      await api.delete(`/users/subjects/${id}`)
      api.get('/users/subjects').then((r) => setSubjects(r.data))
      toast('Subject deleted.', 'success')
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  const addTopic = async (subjectId: number) => {
    const name = window.prompt('Topic name:')
    if (!name?.trim()) return
    try {
      await api.post('/users/topics', { name: name.trim(), subject_id: subjectId })
      api.get('/users/subjects').then((r) => setSubjects(r.data))
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  if (!profile || !subjects) return <SkeletonCards count={2} />

  return (
    <div className="space-y-4 max-w-3xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Settings</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Profile, subjects, preferences and account security.</p>
        </div>
        {user && <Badge color="blue">Level {user.xp} XP · {user.streak}-day streak</Badge>}
      </div>

      {/* Profile */}
      <Card title={<span className="flex items-center gap-2"><User className="h-4 w-4" /> Profile</span>}>
        <form onSubmit={saveProfile} className="grid gap-4 sm:grid-cols-2">
          <Field label="Full name">
            <Input value={profile.name} onChange={(e) => setProfile({ ...profile, name: e.target.value })} />
          </Field>
          <Field label="Education level">
            <Select value={profile.education_level} onChange={(e) => setProfile({ ...profile, education_level: e.target.value })}>
              <option>High School</option>
              <option>B.Tech / B.E.</option>
              <option>B.Sc / B.Com / BA</option>
              <option>M.Tech / M.Sc</option>
              <option>MBA</option>
              <option>Self-paced learner</option>
            </Select>
          </Field>
          <Field label="Target score (%)">
            <Input type="number" min={0} max={100} value={profile.target_score} onChange={(e) => setProfile({ ...profile, target_score: Number(e.target.value) })} />
          </Field>
          <Field label="Exam date">
            <Input type="date" value={profile.exam_date} onChange={(e) => setProfile({ ...profile, exam_date: e.target.value })} />
          </Field>
          <div className="sm:col-span-2">
            <Field label="Learning goals">
              <Textarea value={profile.goals} onChange={(e) => setProfile({ ...profile, goals: e.target.value })} rows={3} />
            </Field>
          </div>
          <div className="sm:col-span-2">
            <Button type="submit" loading={savingProfile}>Save profile</Button>
          </div>
        </form>
      </Card>

      {/* Subjects */}
      <Card
        title={<span className="flex items-center gap-2"><BookOpen className="h-4 w-4" /> Subjects & topics</span>}
        action={
          <div className="flex gap-2">
            <Input value={newSubject} onChange={(e) => setNewSubject(e.target.value)} placeholder="New subject" className="!w-40 !py-1.5" onKeyDown={(e) => e.key === 'Enter' && addSubject()} />
            <Button onClick={addSubject} className="!py-1.5"><Plus className="h-4 w-4" /></Button>
          </div>
        }
      >
        {subjects.length === 0 ? (
          <p className="text-sm text-slate-400 text-center py-6">No subjects yet. Add your first subject above.</p>
        ) : (
          <div className="space-y-3">
            {subjects.map((s) => (
              <div key={s.id} className="rounded-lg border p-4">
                <div className="flex items-center gap-3">
                  <input
                    type="color"
                    value={s.color || '#6366f1'}
                    onChange={(e) => updateSubject(s.id, { color: e.target.value })}
                    className="h-8 w-8 rounded border cursor-pointer"
                    title="Subject color"
                  />
                  <Input value={s.name} onChange={(e) => updateSubject(s.id, { name: e.target.value })} className="!w-44 !py-1.5" />
                  <Select value={s.skill_level} onChange={(e) => updateSubject(s.id, { skill_level: e.target.value })} className="!w-36 !py-1.5">
                    {LEVELS.map((l) => <option key={l}>{l}</option>)}
                  </Select>
                  <div className="flex-1" />
                  <Button variant="secondary" onClick={() => addTopic(s.id)} className="!py-1.5"><Plus className="h-4 w-4" /> Topic</Button>
                  <Button variant="ghost" onClick={() => delSubject(s.id)} className="!py-1.5 text-red-500"><Trash2 className="h-4 w-4" /></Button>
                </div>
                {s.topics.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {s.topics.map((t) => (
                      <Badge key={t.id} color="slate">
                        {t.name}
                        <span className="opacity-60">· {Math.round(t.mastery)}%</span>
                      </Badge>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
        <p className="text-xs text-slate-400 mt-3">Topics and mastery are used by the tutor, quizzes and planner.</p>
      </Card>

      {/* Preferences */}
      <Card title={<span className="flex items-center gap-2"><Settings2 className="h-4 w-4" /> Learning preferences</span>}>
        <form onSubmit={savePrefs} className="grid gap-4 sm:grid-cols-3">
          <Field label="Learning style">
            <Select value={prefs.learning_style} onChange={(e) => setPrefs({ ...prefs, learning_style: e.target.value })}>
              <option>Visual</option>
              <option>Auditory</option>
              <option>Reading/Writing</option>
              <option>Kinesthetic</option>
              <option>Mixed</option>
            </Select>
          </Field>
          <Field label="Daily study minutes">
            <Select value={prefs.daily_study_minutes} onChange={(e) => setPrefs({ ...prefs, daily_study_minutes: Number(e.target.value) })}>
              {[30, 60, 90, 120, 180, 240].map((n) => <option key={n} value={n}>{n} min</option>)}
            </Select>
          </Field>
          <Field label="Notifications">
            <Select value={prefs.notifications_enabled ? 'on' : 'off'} onChange={(e) => setPrefs({ ...prefs, notifications_enabled: e.target.value === 'on' })}>
              <option value="on">Enabled</option>
              <option value="off">Disabled</option>
            </Select>
          </Field>
          <div className="sm:col-span-3">
            <Button type="submit" loading={savingPrefs}>Save preferences</Button>
          </div>
        </form>
      </Card>

      {/* Theme */}
      <Card title={<span className="flex items-center gap-2"><Palette className="h-4 w-4" /> Appearance</span>}>
        <div className="flex items-center gap-2">
          <Button variant={resolved === 'light' ? 'primary' : 'secondary'} onClick={() => setTheme('light')}>Light</Button>
          <Button variant={resolved === 'dark' ? 'primary' : 'secondary'} onClick={() => setTheme('dark')}>Dark</Button>
        </div>
      </Card>

      {/* Password */}
      <Card title={<span className="flex items-center gap-2"><KeyRound className="h-4 w-4" /> Change password</span>}>
        <form onSubmit={savePw} className="grid gap-4 sm:grid-cols-2">
          <Field label="Current password">
            <Input type="password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} required />
          </Field>
          <Field label="New password">
            <Input type="password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} required placeholder="At least 6 characters" />
          </Field>
          <div className="sm:col-span-2">
            <Button type="submit" loading={savingPw}>Update password</Button>
          </div>
        </form>
      </Card>
    </div>
  )
}
