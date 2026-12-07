import { Outlet } from 'react-router-dom'
import Navbar from '../components/Navbar'
import FarmerAssistantWidget from '../components/FarmerAssistantWidget'

export default function MainLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-[#F5F3E9]">
      <Navbar />
      <main className="flex-1">
        <Outlet />
      </main>
      <FarmerAssistantWidget />
    </div>
  )
}
