// Use the same split points for the router and for sidebar navigation intent.
export const navPages = {
  '/admin': () => import('../pages/Admin'),
  '/dashboard': () => import('../pages/Dashboard'),
  '/program': () => import('../pages/PrepProgram'),
  '/practice': () => import('../pages/PracticeList'),
  '/exams': () => import('../pages/Exams'),
  '/progress': () => import('../pages/ProgressDashboard'),
  '/settings': () => import('../pages/Settings'),
}
