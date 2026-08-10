import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, MessagesSquare, FileText, ClipboardList, Layers, CalendarCheck2,
  Code2, Timer, GraduationCap, BarChart3, Trophy, Bell, Search, Settings, GraduationCap as LogoIcon,
} from 'lucide-react'
import { useAuth } from '../../store/auth'

const items = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/tutor', icon: MessagesSquare, label: 'AI Tutor' },
  { to: '/documents', icon: FileText, label: 'Documents' },
  { to: '/quizzes', icon: ClipboardList, label: 'Quizzes' },
  { to: '/flashcards', icon: Layers, label: 'Flashcards' },
  { to: '/planner', icon: CalendarCheck2, label: 'Study Planner' },
  { to: '/coding', icon: Code2, label: 'Coding Tutor' },
  { to: '/exam', icon: GraduationCap, label: 'Exam Mode' },
  { to: '/timer', icon: Timer, label: 'Study Timer' },
  { to: '/progress', icon: BarChart3, label: 'Progress' },
  { to: '/achievements', icon: Trophy, label: 'Achievements' },
  { to: '/notifications', icon: Bell, label: 'Notifications' },
  { to: '/search', icon: Search, label: 'Search' },
  { to: '/settings', icon: Settings, label: 'Settings' },
]

export function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { user } = useAuth()
  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-2 px-5 h-16 shrink-0">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">
          <LogoIcon className="h-5 w-5" />
        </div>
        <div>
          <div className="text-sm font-bold leading-tight">StudyCompanion</div>
          <div className="text-[11px] text-slate-400 leading-tight">AI Study Companion</div>
        </div>
      </div>
      <nav className="flex-1 overflow-y-auto px-3 pb-4 space-y-0.5">
        {items.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            onClick={onNavigate}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition ${
                isActive
                  ? 'bg-brand-50 text-brand-700 dark:bg-brand-500/10 dark:text-brand-400 font-medium'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800'
              }`
            }
          >
            <Icon className="h-4.5 w-4.5 h-5 w-5" />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="px-5 py-4 border-t">
        <div className="text-xs text-slate-400">
          Signed in as{' '}
          <span className="font-medium text-slate-600 dark:text-slate-300">
            {user?.full_name || user?.email}
          </span>
        </div>
      </div>
    </div>
  )
}
