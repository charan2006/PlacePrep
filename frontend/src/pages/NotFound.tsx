import { Link } from 'react-router-dom'
import { Compass } from 'lucide-react'
import ThemeToggle from '../components/ThemeToggle'

export default function NotFound() {
  return (
    <div className="min-h-screen relative flex items-center justify-center px-4 py-16">
      <div className="absolute top-4 right-4"><ThemeToggle /></div>
      <div className="card card-soft p-8 text-center max-w-md animate-fade-up">
        <div className="w-20 h-20 rounded-full bg-primary-100 flex items-center justify-center mx-auto mb-6">
          <Compass className="w-10 h-10 text-primary-600" />
        </div>
        <p className="study-label">Error 404</p>
        <h1 className="text-3xl font-bold mb-3">Lost in the syllabus?</h1>
        <p className="text-gray-600 mb-8">
          That page does not exist. It may have moved, or the link may be out of date.
        </p>
        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <Link to="/dashboard" className="btn-primary">Go to Dashboard</Link>
          <Link to="/" className="btn-outline">Back to Home</Link>
        </div>
      </div>
    </div>
  )
}
