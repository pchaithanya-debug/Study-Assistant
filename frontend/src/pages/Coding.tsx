import { useEffect, useState } from 'react'
import Editor from '@monaco-editor/react'
import { Code2, Bug, Lightbulb, FlaskConical, Rocket, Search, BookOpen, Sparkles } from 'lucide-react'
import { api, errMsg, fmtDate } from '../lib/api'
import { Button, Card, Select, Field, Badge, EmptyState, Skeleton } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'
import Markdown from '../components/Markdown'

interface HistoryItem {
  id: number
  language: string
  problem: string
  created_at: string
  preview: string
}

const languages = ['python', 'javascript', 'java', 'cpp', 'c', 'go', 'rust', 'sql']

const modes = [
  { value: 'explain', label: 'Explain code', icon: BookOpen },
  { value: 'bugs', label: 'Find bugs', icon: Bug },
  { value: 'hints', label: 'Give hints', icon: Lightbulb },
  { value: 'tests', label: 'Write tests', icon: FlaskConical },
  { value: 'improve', label: 'Improve code', icon: Sparkles },
  { value: 'optimize', label: 'Optimize', icon: Rocket },
  { value: 'solution', label: 'Solution', icon: Code2 },
  { value: 'concept', label: 'Concept check', icon: Search },
]

const starter: Record<string, string> = {
  python: '# Write your solution here\ndef solve(data):\n    pass\n\nprint(solve([1, 2, 3]))\n',
  javascript: '// Write your solution here\nfunction solve(data) {\n  \n}\n\nconsole.log(solve([1, 2, 3]));\n',
  java: 'public class Solution {\n    public static void main(String[] args) {\n        System.out.println("Hello");\n    }\n}\n',
  cpp: '#include <iostream>\nusing namespace std;\n\nint main() {\n    cout << "Hello" << endl;\n    return 0;\n}\n',
  sql: 'SELECT * FROM students;\n',
}

export default function Coding() {
  const { toast } = useToast()
  const [language, setLanguage] = useState('python')
  const [code, setCode] = useState(starter.python)
  const [problem, setProblem] = useState('')
  const [mode, setMode] = useState('explain')
  const [response, setResponse] = useState('')
  const [history, setHistory] = useState<HistoryItem[]>([])
  const [busy, setBusy] = useState(false)
  const [loaded, setLoaded] = useState(false)

  const switchLang = (lang: string) => {
    setLanguage(lang)
    setCode(starter[lang] || starter.python)
  }

  useEffect(() => {
    api.get('/coding/history').then((r) => setHistory(r.data)).catch(() => {}).finally(() => setLoaded(true))
  }, [])

  const analyze = async () => {
    if (!code.trim()) return toast('Write some code first', 'error')
    setBusy(true)
    setResponse('')
    try {
      const r = await api.post('/coding/analyze', { language, code, problem, mode })
      setResponse(r.data.response)
      api.get('/coding/history').then((h) => setHistory(h.data)).catch(() => {})
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Coding Tutor</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Get explanations, bug fixes, hints and test cases for your code.
          </p>
        </div>
        <div className="flex gap-2">
          <Field label="Language">
            <Select value={language} onChange={(e) => switchLang(e.target.value)} className="!w-36">
              {languages.map((l) => <option key={l} value={l}>{l}</option>)}
            </Select>
          </Field>
          <Field label="Mode">
            <Select value={mode} onChange={(e) => setMode(e.target.value)} className="!w-40">
              {modes.map((m) => <option key={m.value} value={m.value}>{m.label}</option>)}
            </Select>
          </Field>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card !p-3 space-y-3">
          <InputProblem value={problem} onChange={setProblem} />
          <div className="rounded-lg overflow-hidden border">
            <Editor
              height="380px"
              language={language}
              value={code}
              onChange={(v) => setCode(v || '')}
              theme="vs-dark"
              options={{ fontSize: 13, minimap: { enabled: false }, scrollBeyondLastLine: false }}
            />
          </div>
          <div className="flex items-center gap-2">
            <Button onClick={analyze} loading={busy} className="flex-1">
              {(() => { const I = modes.find((m) => m.value === mode)?.icon || Code2; return <I className="h-4 w-4" /> })()}
              Analyze
            </Button>
            <Button variant="secondary" onClick={() => switchLang(language)}>Reset</Button>
          </div>
        </div>

        <Card title={modes.find((m) => m.value === mode)?.label || 'Result'} className="flex flex-col">
          <div className="flex-1 overflow-y-auto max-h-[520px]">
            {busy ? (
              <div className="space-y-3">
                <Skeleton className="h-4 w-3/4" />
                <Skeleton className="h-4" />
                <Skeleton className="h-4 w-5/6" />
                <Skeleton className="h-4 w-2/3" />
              </div>
            ) : response ? (
              <Markdown content={response} />
            ) : (
              <EmptyState
                icon={<Code2 className="h-10 w-10" />}
                title="No analysis yet"
                message="Write or paste some code and choose what you'd like the tutor to do."
              />
            )}
          </div>
        </Card>
      </div>

      {loaded && history.length > 0 && (
        <Card title="Recent sessions">
          <div className="grid gap-2 md:grid-cols-2">
            {history.map((h) => (
              <div key={h.id} className="flex items-center gap-3 rounded-lg border p-3">
                <Badge color="blue">{h.language}</Badge>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium truncate">{h.problem || 'Untitled problem'}</div>
                  <div className="text-xs text-slate-400 truncate">{h.preview}...</div>
                </div>
                <span className="text-[11px] text-slate-400 shrink-0">{fmtDate(h.created_at)}</span>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}

function InputProblem({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <div>
      <label className="label">Problem statement (optional)</label>
      <input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="e.g. Find the longest palindromic substring"
        className="input"
      />
    </div>
  )
}
