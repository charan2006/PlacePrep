import { Link } from 'react-router-dom'
import ThemeToggle from '../components/ThemeToggle'
import { ArrowRight, Target, Brain, Trophy, Zap, Code2, BarChart3 } from 'lucide-react'

const features = [
  {
    icon: Target,
    title: 'Personalized Prep Plans',
    description: 'AI-generated 8-week preparation programs tailored to your target company, role, resume, and job description.'
  },
  {
    icon: Brain,
    title: 'Smart Question Bank',
    description: 'Access curated interview questions from top companies with solutions, explanations, and AI-generated variations.'
  },
  {
    icon: Code2,
    title: 'In-Browser Code Practice',
    description: 'Write, run, and test your code directly in the browser with instant feedback and AI-powered code review.'
  },
  {
    icon: Trophy,
    title: 'Calibrated Mock Exams',
    description: 'Take full-length mock exams that adapt to your preparation level with detailed performance analytics.'
  },
  {
    icon: BarChart3,
    title: 'Progress Tracking',
    description: 'Track your mastery across topics, identify weak areas, and get personalized recommendations.'
  },
  {
    icon: Zap,
    title: 'AI-Powered Insights',
    description: 'Get resume analysis, JD parsing, code feedback, and exam recommendations powered by advanced AI.'
  }
]

const companies = [
  'Google', 'Microsoft', 'Amazon', 'Meta', 'Apple',
  'Netflix', 'Uber', 'Airbnb', 'Stripe', 'OpenAI'
]

export default function Landing() {
  return (
    <div className="min-h-screen">
      <header className="nav">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center gap-4">
          <Link to="/" className="flex items-center gap-2 font-bold mr-auto">
            <img src="/logo.png" alt="PlacePrep" className="w-8 h-8" />
            PlacePrep
          </Link>
          <Link to="/login" className="btn-secondary">Sign in</Link><ThemeToggle />
        </div>
      </header>
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-b from-soft to-surface">
        <div className="orbs" aria-hidden="true"><div className="orb orb-1" /><div className="orb orb-2" /><div className="orb orb-3" /></div>
        <div className="absolute inset-0 bg-[url('data:image/svg+xml;utf8,%3Csvg%20width%3D%2260%22%20height%3D%2260%22%20viewBox%3D%220%200%2060%2060%22%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%3E%3Cg%20fill%3D%22none%22%20fill-rule%3D%22evenodd%22%3E%3Cg%20fill%3D%22%230ea5e9%22%20fill-opacity%3D%220.03%22%3E%3Cpath%20d%3D%22M36%2034v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6%2034v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6%204V0H4v4H0v2h4v4h2V6h4V4H6z%22%2F%3E%3C%2Fg%3E%3C%2Fg%3E%3C%2Fsvg%3E')]" />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 sm:py-32">
          <div className="text-center max-w-3xl mx-auto animate-fade-up">
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary-100 text-primary-700 text-sm font-medium mb-6">
              <Zap className="w-4 h-4" />
              <span>Your interview study studio</span>
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold text-gray-900 tracking-tight mb-6">
              Your next interview,
              <br />
              <span className="text-grad">one week at a time.</span>
            </h1>
            <p className="text-lg sm:text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
              Personalized placement preparation programs powered by AI. Practice real interview questions,
              track your progress, and take calibrated mock exams to ace your technical interviews.
            </p>
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link
                to="/register"
                className="btn-primary px-8 py-3 text-lg w-full sm:w-auto"
              >
                Start Free Preparation
                <ArrowRight className="w-5 h-5 ml-2" />
              </Link>
              <a
                href="#features"
                className="btn-outline px-8 py-3 text-lg w-full sm:w-auto"
              >
                Learn More
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* Trusted Companies */}
      <section className="py-16 border-y border-gray-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <p className="text-center text-sm font-medium text-gray-500 uppercase tracking-wider mb-8">
            Trusted by aspiring engineers targeting top companies
          </p>
          <div className="flex flex-wrap items-center justify-center gap-8 sm:gap-12 text-muted font-medium">
            {companies.map((company) => (
              <span key={company} className="text-lg sm:text-xl">{company}</span>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-20 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold text-gray-900 mb-4">
              Everything You Need to Prepare
            </h2>
            <p className="text-lg text-gray-600 max-w-2xl mx-auto">
              Comprehensive tools designed to take you from preparation to placement
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {features.map((feature) => (
              <div
                key={feature.title}
                className="card-hover p-6 group"
              >
                <div className="w-12 h-12 rounded-xl bg-primary-100 flex items-center justify-center mb-4 group-hover:bg-primary-200 transition-colors">
                  <feature.icon className="w-6 h-6 text-primary-600" />
                </div>
                <h3 className="text-xl font-semibold text-gray-900 mb-2">{feature.title}</h3>
                <p className="text-gray-600">{feature.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-20 bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold text-gray-900 mb-4">
              How It Works
            </h2>
            <p className="text-lg text-gray-600 max-w-2xl mx-auto">
              Four simple steps to interview readiness
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
            {[
              { step: '01', title: 'Create Profile', desc: 'Sign up and tell us your target company, role, and experience level' },
              { step: '02', title: 'Upload Resume & JD', desc: 'Paste your resume and job description for AI analysis' },
              { step: '03', title: 'Get Personalized Plan', desc: 'Receive an 8-week prep program tailored to your gaps' },
              { step: '04', title: 'Practice & Track', desc: 'Solve problems, take mock exams, and monitor your progress' }
            ].map((item) => (
              <div key={item.step} className="text-center">
                <div className="w-16 h-16 rounded-2xl bg-primary-600 text-white flex items-center justify-center mx-auto mb-4 text-2xl font-bold">
                  {item.step}
                </div>
                <h3 className="text-lg font-semibold text-gray-900 mb-2">{item.title}</h3>
                <p className="text-gray-600 text-sm">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 sunrise-aside">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-3xl sm:text-4xl font-bold text-white mb-4">
            Ready to Start Your Preparation?
          </h2>
          <p className="text-white text-lg mb-8 max-w-2xl mx-auto">
            Choose your target role and turn your job description into a weekly practice plan.
          </p>
          <Link
            to="/register"
            className="inline-flex items-center gap-2 px-8 py-3 text-lg bg-white text-primary-600 rounded-lg font-semibold hover:bg-primary-50 transition-colors"
          >
            Get Started Free
            <ArrowRight className="w-5 h-5" />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-[#2c1810] text-orange-100 py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <div className="w-8 h-8 rounded-lg bg-white flex items-center justify-center">
                  <img src="/logo.png" alt="PlacePrep" className="w-5 h-5" />
                </div>
                <span className="font-bold text-xl text-white">PlacePrep</span>
              </div>
              <p className="text-sm">Your placement preparation partner. Prepare smarter, not harder.</p>
            </div>
            <div>
              <h4 className="font-semibold text-white mb-4">Product</h4>
              <ul className="space-y-2 text-sm">
                <li><a href="#features" className="hover:text-white">Features</a></li>
                <li><a href="#how-it-works" className="hover:text-white">How it works</a></li>
                <li><Link to="/register" className="hover:text-white">Get started</Link></li>
              </ul>
            </div>
            <div>
              <h4 className="font-semibold text-white mb-4">Account</h4>
              <ul className="space-y-2 text-sm">
                <li><Link to="/login" className="hover:text-white">Sign in</Link></li>
                <li><Link to="/register" className="hover:text-white">Create account</Link></li>
                <li><Link to="/forgot-password" className="hover:text-white">Reset password</Link></li>
              </ul>
            </div>
          </div>
          <div className="border-t border-gray-800 mt-8 pt-8 text-center text-sm">
            © {new Date().getFullYear()} PlacePrep. All rights reserved.
          </div>
        </div>
      </footer>
    </div>
  )
}
