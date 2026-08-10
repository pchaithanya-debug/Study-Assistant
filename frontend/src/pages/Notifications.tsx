import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bell, BellRing, CheckCheck, Trophy, ClipboardList, FileText, Timer, MessageSquare, Sparkles, CalendarCheck2 } from 'lucide-react'
import { api, errMsg, fmtDate, fmtTime } from '../lib/api'
import { Card, Badge, Button, EmptyState, SkeletonCards } from '../components/ui/primitives'
import { useToast } from '../components/ui/Toast'

interface Notification {
  id: number
  title: string
  message: string
  type: string
  is_read: boolean
  link: string
  created_at: string
}

const typeIcon: Record<string, React.ReactNode> = {
  achievement: <Trophy className="h-4 w-4 text-amber-500" />,
  quiz: <ClipboardList className="h-4 w-4 text-violet-500" />,
  document: <FileText className="h-4 w-4 text-brand-500" />,
  study: <Timer className="h-4 w-4 text-emerald-500" />,
  tutor: <MessageSquare className="h-4 w-4 text-brand-500" />,
  challenge: <Sparkles className="h-4 w-4 text-amber-500" />,
  plan: <CalendarCheck2 className="h-4 w-4 text-emerald-500" />,
}

export default function Notifications() {
  const { toast } = useToast()
  const [notifs, setNotifs] = useState<Notification[] | null>(null)

  const load = () =>
    api.get('/notifications').then((r) => setNotifs(r.data)).catch((e) => toast(errMsg(e), 'error'))

  useEffect(() => { load() }, [])

  const markRead = async (n: Notification) => {
    if (n.is_read) return
    try {
      await api.post(`/notifications/${n.id}/read`)
      setNotifs((xs) => xs?.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)) || null)
    } catch (e) { toast(errMsg(e), 'error') }
  }

  const markAll = async () => {
    try {
      await api.post('/notifications/read-all')
      setNotifs((xs) => xs?.map((x) => ({ ...x, is_read: true })) || null)
      toast('All notifications marked as read.', 'success')
    } catch (e) { toast(errMsg(e), 'error') }
  }

  if (!notifs) return <SkeletonCards count={3} />

  const unread = notifs.filter((n) => !n.is_read).length

  return (
    <div className="max-w-2xl mx-auto space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Notifications</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">{unread} unread</p>
        </div>
        <div className="flex items-center gap-2">
          {unread > 0 && <Badge color="red">{unread} new</Badge>}
          <Button variant="secondary" onClick={markAll} disabled={unread === 0}>
            <CheckCheck className="h-4 w-4" /> Mark all read
          </Button>
        </div>
      </div>

      {notifs.length === 0 ? (
        <Card>
          <EmptyState icon={<Bell className="h-10 w-10" />} title="No notifications" message="Achievements, quiz results, study reminders and more will appear here." />
        </Card>
      ) : (
        <div className="space-y-2">
          {notifs.map((n) => (
            <Card key={n.id} className={`!p-4 ${n.is_read ? '' : 'border-brand-200 dark:border-brand-500/30 bg-brand-50/40 dark:bg-brand-500/5'}`}>
              <div className="flex items-start gap-3">
                <div className="mt-0.5 shrink-0">{typeIcon[n.type] || <BellRing className="h-4 w-4 text-slate-400" />}</div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className={`text-sm font-medium ${n.is_read ? 'text-slate-600 dark:text-slate-300' : 'text-slate-900 dark:text-white'}`}>{n.title}</span>
                    {!n.is_read && <span className="h-2 w-2 rounded-full bg-brand-500 shrink-0" />}
                  </div>
                  <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">{n.message}</p>
                  <div className="mt-1.5 text-[11px] text-slate-400 flex items-center gap-2">
                    {fmtDate(n.created_at)} {fmtTime(n.created_at)}
                    {n.link && (
                      <Link to={n.link} onClick={() => markRead(n)} className="text-brand-600 dark:text-brand-400 hover:underline">
                        View →
                      </Link>
                    )}
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
