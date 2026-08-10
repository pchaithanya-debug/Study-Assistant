import { Routes, Route, Navigate } from 'react-router-dom'
import { ToastProvider } from './components/ui/Toast'
import { Layout } from './components/layout/Layout'
import { useAuth } from './store/auth'
import Landing from './pages/Landing'
import Login from './pages/Login'
import Signup from './pages/Signup'
import Onboarding from './pages/Onboarding'
import Dashboard from './pages/Dashboard'
import Tutor from './pages/Tutor'
import Documents from './pages/Documents'
import DocumentDetail from './pages/DocumentDetail'
import Quizzes from './pages/Quizzes'
import QuizTake from './pages/QuizTake'
import Flashcards from './pages/Flashcards'
import Planner from './pages/Planner'
import Coding from './pages/Coding'
import Exam from './pages/Exam'
import Timer from './pages/Timer'
import Progress from './pages/Progress'
import Achievements from './pages/Achievements'
import Notifications from './pages/Notifications'
import Search from './pages/Search'
import Settings from './pages/Settings'

function Protected() {
  const { user, loading } = useAuth()
  if (loading) return null
  if (!user) return <Navigate to="/login" replace />
  return <Layout />
}

export default function App() {
  return (
    <ToastProvider>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route element={<Protected />}>
          <Route path="/onboarding" element={<Onboarding />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/tutor" element={<Tutor />} />
          <Route path="/documents" element={<Documents />} />
          <Route path="/documents/:id" element={<DocumentDetail />} />
          <Route path="/quizzes" element={<Quizzes />} />
          <Route path="/quizzes/:id" element={<QuizTake />} />
          <Route path="/flashcards" element={<Flashcards />} />
          <Route path="/planner" element={<Planner />} />
          <Route path="/coding" element={<Coding />} />
          <Route path="/exam" element={<Exam />} />
          <Route path="/timer" element={<Timer />} />
          <Route path="/progress" element={<Progress />} />
          <Route path="/achievements" element={<Achievements />} />
          <Route path="/notifications" element={<Notifications />} />
          <Route path="/search" element={<Search />} />
          <Route path="/settings" element={<Settings />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ToastProvider>
  )
}
