import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Menu, Bell, Moon, Sun, Flame, LogOut, Search } from 'lucide-react'
import { useAuth } from '../../store/auth'
import { useTheme } from '../../store/theme'
import { api } from '../../lib/api'

export function Topbar({ onMenu }: { onMenu: () => void }) {
  const { user, logout } = useAuth()
  const { resolved, setTheme } = useTheme()
  const [unread, setUnread] = useState(0)

  useEffect(() => {
    api
      .get('/notifications/unread-count')
      .then((r) => setUnread(r.data.count))
      .catch(() => {})
  }, [])

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b bg-white/80 dark:bg-slate-900/80 backdrop-blur px-4 lg:px-6">
      <button className="lg:hidden btn-ghost !px-2" onClick={onMenu}>
        <Menu className="h-5 w-5" />
      </button>

      <Link to="/search" className="hidden sm:flex flex-1 max-w-sm items-center gap-2 rounded-lg border px-3 py-2 text-sm text-slate-400 hover:border-brand-500/50">
        <Search className="h-4 w-4" />
        Search your documents, quizzes, notes...
      </Link>
      <div className="flex-1 sm:hidden" />

      <div className="ml-auto flex items-center gap-1.5">
        {user && user.streak > 0 && (
          <div className="hidden md:flex items-center gap-1 text-sm text-orange-500">
            <Flame className="h-4 w-4" />
            {user.streak}
          </div>
        )}
        <button
          onClick={() => setTheme(resolved === 'dark' ? 'light' : 'dark')}
          className="btn-ghost !px-2"
          title="Toggle theme"
        >
          {resolved === 'dark' ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
        </button>
        <Link to="/notifications" className="relative btn-ghost !px-2" title="Notifications">
          <Bell className="h-5 w-5" />
          {unread > 0 && (
            <span className="absolute -top-0.5 -right-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-red-500 text-[10px] font-bold text-white">
              {unread > 9 ? '9+' : unread}
            </span>
          )}
        </Link>
        <button className="btn-ghost !px-2" onClick={logout} title="Log out">
          <LogOut className="h-5 w-5" />
        </button>
      </div>
    </header>
  )
}
