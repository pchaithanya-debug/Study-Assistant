import { useEffect, useRef, useState, FormEvent, KeyboardEvent } from 'react'
import { Link } from 'react-router-dom'
import {
  Send, Plus, Trash2, Pencil, Check, X, Brain, FileText, Sparkles,
} from 'lucide-react'
import { api, errMsg, fmtTime } from '../lib/api'
import { Button, Card, Input, Badge, EmptyState, Skeleton } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'
import Markdown from '../components/Markdown'

interface Conversation {
  id: number
  title: string
  created_at: string
  updated_at: string
}

interface Message {
  id: number
  role: string
  content: string
  created_at: string
}

interface Source {
  document_id: number
  filename: string
  page_number: number
  snippet: string
}

const modes = [
  { value: '', label: 'Normal' },
  { value: 'simple', label: 'Simple' },
  { value: 'detailed', label: 'Detailed' },
  { value: 'examples', label: 'Examples' },
  { value: 'analogies', label: 'Analogies' },
  { value: 'steps', label: 'Step-by-step' },
  { value: 'summary', label: 'Summary' },
  { value: 'quiz', label: 'Quiz me' },
  { value: 'hint', label: 'Hints' },
  { value: 'mistake', label: 'Explain mistake' },
  { value: 'revision', label: 'Revision' },
]

export default function Tutor() {
  const { toast } = useToast()
  const [convs, setConvs] = useState<Conversation[]>([])
  const [activeId, setActiveId] = useState<number | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [sources, setSources] = useState<Source[]>([])
  const [input, setInput] = useState('')
  const [mode, setMode] = useState('')
  const [q, setQ] = useState('')
  const [busy, setBusy] = useState(false)
  const [loadingConvs, setLoadingConvs] = useState(true)
  const [loadingMsgs, setLoadingMsgs] = useState(false)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editTitle, setEditTitle] = useState('')
  const [expandedSource, setExpandedSource] = useState<number | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)

  const loadConvs = async (search = '') => {
    setLoadingConvs(true)
    try {
      const r = await api.get('/tutor/conversations', { params: search ? { q: search } : {} })
      setConvs(r.data)
      if (!r.data.some((c: Conversation) => c.id === activeId)) setActiveId(null)
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setLoadingConvs(false)
    }
  }

  useEffect(() => {
    loadConvs()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (activeId == null) {
      setMessages([])
      setSources([])
      return
    }
    setLoadingMsgs(true)
    setMessages([])
    setSources([])
    api
      .get(`/tutor/conversations/${activeId}`)
      .then((r) => setMessages(r.data.messages || []))
      .catch((e) => toast(errMsg(e), 'error'))
      .finally(() => setLoadingMsgs(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeId])

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, busy, loadingMsgs])

  const newConv = async () => {
    try {
      const r = await api.post('/tutor/conversations')
      await loadConvs()
      setActiveId(r.data.id)
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  const rename = async (id: number) => {
    if (!editTitle.trim()) return setEditingId(null)
    try {
      await api.patch(`/tutor/conversations/${id}`, { title: editTitle.trim() })
      setEditingId(null)
      await loadConvs(q)
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  const delConv = async (id: number) => {
    if (!window.confirm('Delete this conversation?')) return
    try {
      await api.delete(`/tutor/conversations/${id}`)
      if (activeId === id) setActiveId(null)
      await loadConvs(q)
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  const send = async (e?: FormEvent) => {
    e?.preventDefault()
    const msg = input.trim()
    if (!msg || busy) return
    setInput('')
    setBusy(true)
    setSources([])
    // optimistic user message
    const tempId = Date.now()
    setMessages((m) => [...m, { id: tempId, role: 'user', content: msg, created_at: new Date().toISOString() }])
    try {
      const r = await api.post('/tutor/chat', { message: msg, conversation_id: activeId, mode: mode || undefined })
      setActiveId(r.data.conversation_id)
      setMessages((m) => [
        ...m.filter((x) => x.id !== tempId),
        { id: r.data.message_id, role: 'user', content: msg, created_at: new Date().toISOString() },
        { id: r.data.message_id + 1, role: 'assistant', content: r.data.reply, created_at: new Date().toISOString() },
      ])
      setSources(r.data.sources || [])
      await loadConvs()
    } catch (err) {
      toast(errMsg(err), 'error')
      setMessages((m) => m.filter((x) => x.id !== tempId))
      setInput(msg)
    } finally {
      setBusy(false)
    }
  }

  const onKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) send()
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">AI Tutor</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Grounded in your subjects, weak topics and uploaded documents.
          </p>
        </div>
        <Button onClick={newConv}>
          <Plus className="h-4 w-4" /> New conversation
        </Button>
      </div>

      <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
        {/* Conversations */}
        <div className="card !p-3 h-fit lg:h-[calc(100vh-14rem)] lg:sticky lg:top-20">
          <div className="relative mb-2">
            <Input
              placeholder="Search conversations..."
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && loadConvs(q)}
              className="!pl-8"
            />
            <Brain className="absolute left-2.5 top-2.5 h-4 w-4 text-slate-400 pointer-events-none" />
          </div>
          <div className="space-y-1 max-h-[calc(100vh-20rem)] overflow-y-auto">
            {loadingConvs ? (
              <div className="space-y-2 p-2">
                {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-9" />)}
              </div>
            ) : convs.length === 0 ? (
              <EmptyState title="No conversations yet" message="Start chatting with your AI tutor." />
            ) : (
              convs.map((c) => (
                <div
                  key={c.id}
                  onClick={() => setActiveId(c.id)}
                  className={`group flex items-center gap-2 rounded-lg px-2 py-2 text-sm cursor-pointer transition ${
                    activeId === c.id
                      ? 'bg-brand-50 text-brand-700 dark:bg-brand-500/10 dark:text-brand-400'
                      : 'hover:bg-slate-100 dark:hover:bg-slate-800'
                  }`}
                >
                  {editingId === c.id ? (
                    <>
                      <Input
                        autoFocus
                        value={editTitle}
                        onChange={(e) => setEditTitle(e.target.value)}
                        className="!py-1 text-xs"
                        onClick={(e) => e.stopPropagation()}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') rename(c.id)
                          if (e.key === 'Escape') setEditingId(null)
                        }}
                      />
                      <button onClick={(e) => { e.stopPropagation(); rename(c.id) }} className="text-emerald-600 shrink-0">
                        <Check className="h-4 w-4" />
                      </button>
                      <button onClick={(e) => { e.stopPropagation(); setEditingId(null) }} className="text-slate-400 shrink-0">
                        <X className="h-4 w-4" />
                      </button>
                    </>
                  ) : (
                    <>
                      <span className="flex-1 truncate">{c.title}</span>
                      <span className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition">
                        <button
                          onClick={(e) => { e.stopPropagation(); setEditingId(c.id); setEditTitle(c.title) }}
                          className="p-1 text-slate-400 hover:text-brand-600"
                          title="Rename"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={(e) => { e.stopPropagation(); delConv(c.id) }}
                          className="p-1 text-slate-400 hover:text-red-500"
                          title="Delete"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </span>
                    </>
                  )}
                </div>
              ))
            )}
          </div>
        </div>

        {/* Chat */}
        <Card className="!p-0 flex flex-col h-[calc(100vh-10rem)] min-h-[480px]">
          <div className="flex items-center gap-2 border-b px-4 py-3">
            <Sparkles className="h-4 w-4 text-brand-500" />
            <span className="text-sm font-medium">Tutor chat</span>
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value)}
              className="ml-auto input !w-auto !py-1.5 text-xs"
              title="Response style"
            >
              {modes.map((m) => (
                <option key={m.value} value={m.value}>{m.label}</option>
              ))}
            </select>
          </div>

          <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4">
            {loadingMsgs ? (
              <div className="space-y-4">
                {Array.from({ length: 3 }).map((_, i) => (
                  <div key={i} className={i % 2 ? 'ml-auto' : ''}>
                    <Skeleton className="h-12 w-64 max-w-[80%]" />
                  </div>
                ))}
              </div>
            ) : messages.length === 0 ? (
              <EmptyState
                icon={<Brain className="h-10 w-10" />}
                title="Ask anything"
                message="Try: 'Explain recursion with an example', 'Quiz me on SQL joins', 'Summarize my weak topics'."
              />
            ) : (
              messages.map((m) => (
                <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div
                    className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm ${
                      m.role === 'user'
                        ? 'bg-brand-600 text-white rounded-br-sm whitespace-pre-wrap'
                        : 'bg-slate-100 dark:bg-slate-800 rounded-bl-sm'
                    }`}
                  >
                    {m.role === 'user' ? m.content : <Markdown content={m.content} />}
                    <div className={`text-[10px] mt-1 ${m.role === 'user' ? 'text-brand-200' : 'text-slate-400'}`}>
                      {fmtTime(m.created_at)}
                    </div>
                  </div>
                </div>
              ))
            )}
            {busy && (
              <div className="flex items-center gap-2 text-sm text-slate-400">
                <Skeleton className="h-5 w-5 rounded-full" />
                Thinking...
              </div>
            )}
          </div>

          {sources.length > 0 && (
            <div className="border-t px-4 py-2 space-y-1.5">
              <div className="text-[11px] uppercase tracking-wide text-slate-400">Sources</div>
              {sources.map((s, i) => (
                <div key={i} className="rounded-lg border px-3 py-2">
                  <button
                    className="flex items-center gap-2 text-xs font-medium text-brand-600 dark:text-brand-400 w-full text-left"
                    onClick={() => setExpandedSource(expandedSource === i ? null : i)}
                  >
                    <FileText className="h-3.5 w-3.5" />
                    {s.filename} · page {s.page_number}
                  </button>
                  {expandedSource === i && (
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1.5 line-clamp-4">"{s.snippet}"</p>
                  )}
                </div>
              ))}
            </div>
          )}

          <form onSubmit={send} className="flex gap-2 border-t p-3">
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={onKeyDown}
              placeholder={activeId == null ? 'Ask anything to get started...' : 'Continue the conversation...'}
              autoFocus
            />
            <Button type="submit" loading={busy} disabled={!input.trim()}>
              <Send className="h-4 w-4" />
            </Button>
          </form>
        </Card>
      </div>

      <p className="text-xs text-slate-400 flex items-center gap-1">
        <FileText className="h-3.5 w-3.5" />
        <Link to="/documents" className="text-brand-600 dark:text-brand-400 hover:underline">Upload documents</Link> to let the tutor answer from your own notes.
        <Badge color="slate">markdown supported</Badge>
      </p>
    </div>
  )
}
