import { useEffect, useRef, useState, ChangeEvent } from 'react'
import { Link } from 'react-router-dom'
import { FileText, Upload, Trash2, File, Loader2, AlertCircle, CheckCircle2, Clock } from 'lucide-react'
import { api, errMsg, fmtDate, fmtMinutes } from '../lib/api'
import { Button, Card, Badge, EmptyState, SkeletonCards } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface Doc {
  id: number
  filename: string
  original_name: string
  file_type: string
  size_bytes: number
  status: string
  page_count: number
  created_at: string
  summary: string
  key_concepts: string[]
}

const statusBadge = (s: string) => {
  if (s === 'ready') return <Badge color="green"><CheckCircle2 className="h-3 w-3" /> Ready</Badge>
  if (s === 'processing') return <Badge color="amber"><Loader2 className="h-3 w-3 animate-spin" /> Processing</Badge>
  return <Badge color="red"><AlertCircle className="h-3 w-3" /> Failed</Badge>
}

export default function Documents() {
  const { toast } = useToast()
  const [docs, setDocs] = useState<Doc[] | null>(null)
  const [uploading, setUploading] = useState(false)
  const [dragOver, setDragOver] = useState(false)
  const fileRef = useRef<HTMLInputElement>(null)

  const load = () =>
    api.get('/documents').then((r) => setDocs(r.data)).catch((e) => toast(errMsg(e), 'error'))

  useEffect(() => { load() }, [])

  const upload = async (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    setUploading(true)
    try {
      const r = await api.post('/documents/upload', fd)
      toast(`Uploaded "${file.name}" — processing started.`, 'success')
      if (r.data.id) await load()
    } catch (e) {
      toast(errMsg(e), 'error')
    } finally {
      setUploading(false)
    }
  }

  const onFile = (e: ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0]
    if (f) upload(f)
    e.target.value = ''
  }

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragOver(false)
    const f = e.dataTransfer.files?.[0]
    if (f) upload(f)
  }

  const del = async (d: Doc) => {
    if (!window.confirm(`Delete "${d.original_name}" and its indexed chunks?`)) return
    try {
      await api.delete(`/documents/${d.id}`)
      toast('Document deleted.', 'success')
      await load()
    } catch (e) {
      toast(errMsg(e), 'error')
    }
  }

  if (!docs) return <SkeletonCards count={4} />

  const readyCount = docs.filter((d) => d.status === 'ready').length

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Documents</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Upload notes (PDF, TXT, DOCX). We extract, chunk and index them for RAG.
          </p>
        </div>
        <Button onClick={() => fileRef.current?.click()} loading={uploading}>
          {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
          Upload document
        </Button>
        <input ref={fileRef} type="file" accept=".pdf,.txt,.docx" className="hidden" onChange={onFile} />
      </div>

      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
        onClick={() => fileRef.current?.click()}
        className={`cursor-pointer rounded-xl border-2 border-dashed p-8 text-center transition ${
          dragOver ? 'border-brand-500 bg-brand-50/50 dark:bg-brand-500/10' : 'border-slate-300 dark:border-slate-700 hover:border-brand-400'
        }`}
      >
        <Upload className="h-8 w-8 mx-auto text-slate-400 mb-2" />
        <p className="text-sm font-medium">Drop your study notes here</p>
        <p className="text-xs text-slate-400 mt-1">or click to browse · {readyCount} ready document{readyCount !== 1 && 's'}</p>
      </div>

      {docs.length === 0 ? (
        <Card>
          <EmptyState
            icon={<FileText className="h-10 w-10" />}
            title="No documents yet"
            message="Upload a PDF or notes file to enable document Q&A, summaries and flashcards."
          />
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {docs.map((d) => (
            <Card key={d.id} className="!p-4 flex flex-col gap-3">
              <div className="flex items-start gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-brand-50 text-brand-600 dark:bg-brand-500/10 dark:text-brand-400">
                  <File className="h-5 w-5" />
                </div>
                <div className="flex-1 min-w-0">
                  <Link
                    to={`/documents/${d.id}`}
                    className="block text-sm font-medium truncate hover:text-brand-600 dark:hover:text-brand-400"
                  >
                    {d.original_name}
                  </Link>
                  <div className="text-xs text-slate-400 mt-0.5 flex items-center gap-1">
                    {d.file_type.toUpperCase()} · {fmtMinutes(Math.max(1, Math.round(d.size_bytes / 2000)))}
                  </div>
                </div>
                <button
                  onClick={() => del(d)}
                  className="text-slate-400 hover:text-red-500 shrink-0"
                  title="Delete"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
              <div className="flex items-center justify-between">
                {statusBadge(d.status)}
                <span className="text-[11px] text-slate-400 flex items-center gap-1">
                  <Clock className="h-3 w-3" /> {fmtDate(d.created_at)}
                </span>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
