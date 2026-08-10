import { Link } from 'react-router-dom'
import {
  GraduationCap, Sparkles, MessagesSquare, FileText, ClipboardList, Layers,
  CalendarCheck2, Code2, Timer, BarChart3, Trophy, ArrowRight,
} from 'lucide-react'
import { useAuth } from '../store/auth'

const features = [
  { icon: MessagesSquare, title: 'Personalized AI Tutor', desc: 'Adapts explanations to your level, learning style and weak topics.' },
  { icon: FileText, title: 'Ask Your Documents', desc: 'Upload PDFs, DOCX and TXT notes. Ask questions answered from your own material (RAG).' },
  { icon: ClipboardList, title: 'Adaptive Quizzes', desc: 'Quizzes that get harder when you improve and target your weak topics.' },
  { icon: Layers, title: 'Flashcards + Spaced Repetition', desc: 'Retention-optimized reviews scheduled by a real spaced-repetition algorithm.' },
  { icon: CalendarCheck2, title: 'AI Study Planner', desc: 'A dynamic plan that adapts to your performance, exam date and available time.' },
  { icon: Code2, title: 'AI Coding Tutor', desc: 'Monaco editor with hints, bug detection, test cases and concept explanations.' },
  { icon: Timer, title: 'Focus Timer', desc: 'Pomodoro study sessions tracked and woven into your analytics.' },
  { icon: BarChart3, title: 'Progress Analytics', desc: 'Real charts built from your actual quiz, session and task history.' },
  { icon: Trophy, title: 'XP, Streaks & Achievements', desc: 'Earn XP for real study activity and unlock achievements that matter.' },
]

export default function Landing() {
  const { user } = useAuth()
  return (
    <div className="min-h-full">
      <header className="border-b bg-white/70 dark:bg-slate-900/70 backdrop-blur sticky top-0 z-20">
        <div className="mx-auto max-w-6xl px-5 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">
              <GraduationCap className="h-5 w-5" />
            </div>
            <span className="font-bold">StudyCompanion</span>
          </div>
          <div className="flex items-center gap-2">
            {user ? (
              <Link to="/dashboard" className="btn-primary">Open Dashboard</Link>
            ) : (
              <>
                <Link to="/login" className="btn-ghost">Log in</Link>
                <Link to="/signup" className="btn-primary">Get Started <ArrowRight className="h-4 w-4" /></Link>
              </>
            )}
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-5 pt-16 pb-12 text-center">
        <div className="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium text-brand-600 dark:text-brand-400 mb-5">
          <Sparkles className="h-3.5 w-3.5" /> Your Personalized AI Tutor That Learns How You Learn
        </div>
        <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight max-w-3xl mx-auto">
          Learn smarter with an AI companion that <span className="text-brand-600 dark:text-brand-400">remembers everything</span> about how you learn
        </h1>
        <p className="mt-4 text-lg text-slate-500 dark:text-slate-400 max-w-2xl mx-auto">
          Upload your notes, chat with an adaptive tutor, take quizzes, track weak topics and follow a study plan
          that changes as you improve.
        </p>
        {!user && (
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <Link to="/signup" className="btn-primary !px-6 !py-3 !text-base">Create free account</Link>
            <Link to="/login" className="btn-secondary !px-6 !py-3 !text-base">Log in</Link>
          </div>
        )}
      </section>

      <section className="mx-auto max-w-6xl px-5 pb-16">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {features.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="card hover:shadow-pop transition">
              <Icon className="h-6 w-6 text-brand-500 mb-3" />
              <h3 className="font-semibold text-sm mb-1">{title}</h3>
              <p className="text-sm text-slate-500 dark:text-slate-400">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="border-t py-12">
        <div className="mx-auto max-w-6xl px-5 text-center">
          <h2 className="text-2xl font-bold mb-2">Built for real learning outcomes</h2>
          <p className="text-slate-500 dark:text-slate-400 max-w-2xl mx-auto">
            Every user gets a completely isolated learning environment. Your data drives your tutor, your
            quizzes, your recommendations and your analytics — nothing is shared, nothing is hard-coded.
          </p>
        </div>
      </section>

      <footer className="border-t py-6 text-center text-xs text-slate-400">
        StudyCompanion · Free & open-source first · Gemini, Ollama, ChromaDB, FastAPI, React
      </footer>
    </div>
  )
}
