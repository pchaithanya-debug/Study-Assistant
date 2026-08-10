import { useState, FormEvent } from 'react'
import { Link, useNavigate, Navigate } from 'react-router-dom'
import { GraduationCap } from 'lucide-react'
import { useAuth } from '../store/auth'
import { useToast } from '../components/ui/Toast'
import { Button, Input, Field } from '../components/ui/primitives'
import { errMsg } from '../lib/api'

export default function Signup() {
  const { user, register } = useAuth()
  const { toast } = useToast()
  const nav = useNavigate()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)

  if (user) return <Navigate to="/dashboard" replace />

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (password.length < 6) {
      toast('Password must be at least 6 characters', 'error')
      return
    }
    setLoading(true)
    try {
      await register(email, password, name)
      toast('Account created!', 'success')
      nav('/onboarding')
    } catch (err) {
      toast(errMsg(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-full flex items-center justify-center p-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-6">
          <div className="inline-flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600 text-white mb-3">
            <GraduationCap className="h-7 w-7" />
          </div>
          <h1 className="text-xl font-bold">Create your account</h1>
          <p className="text-sm text-slate-400 mt-1">Free forever. Set up your learning profile next.</p>
        </div>
        <form onSubmit={submit} className="card space-y-4">
          <Field label="Full name">
            <Input value={name} onChange={(e) => setName(e.target.value)} required placeholder="Alex Johnson" />
          </Field>
          <Field label="Email">
            <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="you@example.com" />
          </Field>
          <Field label="Password" hint="At least 6 characters">
            <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required placeholder="••••••••" />
          </Field>
          <Button type="submit" className="w-full" loading={loading}>Create account</Button>
        </form>
        <p className="text-center text-sm text-slate-500 mt-4">
          Already have an account? <Link to="/login" className="text-brand-600 font-medium">Log in</Link>
        </p>
      </div>
    </div>
  )
}
