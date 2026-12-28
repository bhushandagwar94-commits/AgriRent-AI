import { Component, Suspense, lazy } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { MotionConfig } from 'framer-motion'
import { AuthProvider } from './context/AuthContext'
import { LanguageProvider } from './context/LanguageContext'
import MainLayout from './layouts/MainLayout'
import ProtectedRoute from './components/ProtectedRoute'
import HomePage from './pages/HomePage'

const BrowseEquipmentPage = lazy(() => import('./pages/BrowseEquipmentPage'))
const CatalogPage = lazy(() => import('./pages/CatalogPage'))
const CatalogDetailPage = lazy(() => import('./pages/CatalogDetailPage'))
const EquipmentDetailPage = lazy(() => import('./pages/EquipmentDetailPage'))
const RecommendPage = lazy(() => import('./pages/RecommendPage'))
const LoginPage = lazy(() => import('./pages/LoginPage'))
const RegisterPage = lazy(() => import('./pages/RegisterPage'))
const FarmerDashboard = lazy(() => import('./pages/FarmerDashboard'))
const OwnerDashboard = lazy(() => import('./pages/OwnerDashboard'))
const AdminDashboard = lazy(() => import('./pages/AdminDashboard'))

function RouteLoadingFallback() {
  return (
    <div className="mx-auto flex min-h-[55vh] max-w-5xl items-center justify-center px-4 py-12">
      <div className="flex items-center gap-3 rounded-2xl border border-[#DDE7D5] bg-white px-5 py-3 text-sm font-semibold text-[#102C24] shadow-2xs">
        <span className="h-3 w-3 animate-ping rounded-full bg-[#174B38]" />
        Loading AgriRent AI...
      </div>
    </div>
  )
}

class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, message: '' }
  }
  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || 'Unexpected rendering error' }
  }
  render() {
    if (this.state.hasError) {
      return (
        <div className="mx-auto max-w-2xl p-8 text-center">
          <h2 className="text-xl font-bold text-[#102C24]">Something went wrong</h2>
          <p className="mt-2 text-sm text-red-700">{this.state.message}</p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="btn-primary mt-4"
          >
            Reload Page
          </button>
        </div>
      )
    }
    return this.props.children
  }
}

export default function App() {
  return (
    <ErrorBoundary>
      <MotionConfig reducedMotion="user">
        <LanguageProvider>
          <AuthProvider>
            <BrowserRouter>
              <Suspense fallback={<RouteLoadingFallback />}>
                <Routes>
                  <Route element={<MainLayout />}>
                    <Route path="/" element={<HomePage />} />
                    <Route path="/equipment" element={<BrowseEquipmentPage />} />
                    <Route path="/catalog" element={<CatalogPage />} />
                    <Route path="/catalog/:id" element={<CatalogDetailPage />} />
                    <Route path="/equipment/:id" element={<EquipmentDetailPage />} />
                    <Route path="/recommend" element={<RecommendPage />} />
                    <Route path="/login" element={<LoginPage />} />
                    <Route path="/register" element={<RegisterPage />} />

                    <Route
                      path="/farmer"
                      element={
                        <ProtectedRoute allowedRoles={['farmer']}>
                          <FarmerDashboard />
                        </ProtectedRoute>
                      }
                    />
                    <Route
                      path="/owner"
                      element={
                        <ProtectedRoute allowedRoles={['owner']}>
                          <OwnerDashboard />
                        </ProtectedRoute>
                      }
                    />
                    <Route
                      path="/admin"
                      element={
                        <ProtectedRoute allowedRoles={['admin']}>
                          <AdminDashboard />
                        </ProtectedRoute>
                      }
                    />
                  </Route>
                </Routes>
              </Suspense>
            </BrowserRouter>
          </AuthProvider>
        </LanguageProvider>
      </MotionConfig>
    </ErrorBoundary>
  )
}
