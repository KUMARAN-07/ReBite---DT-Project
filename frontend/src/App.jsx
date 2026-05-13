import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import HostelManagement from './pages/HostelManagement';
import InstitutionManagement from './pages/InstitutionManagement';
import StakeholderApproval from './pages/StakeholderApproval';
import StakeholderMarketplace from './pages/StakeholderMarketplace';
import BiogasDashboard from './pages/BiogasDashboard';
import Sidebar from './components/Sidebar';

const ProtectedRoute = ({ children, roles = [] }) => {
    const token = localStorage.getItem('token');
    const userRole = localStorage.getItem('role');
    
    if (!token) return <Navigate to="/login" />;
    if (roles.length > 0 && !roles.includes(userRole)) return <Navigate to="/dashboard" />;
    
    return children;
};

const MainLayout = ({ children }) => {
    return (
        <div className="flex min-h-screen bg-slate-50">
            <Sidebar />
            <main className="flex-1 min-w-0 overflow-auto">
                {children}
            </main>
        </div>
    );
};

function App() {
    return (
        <Router>
            <Routes>
                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />
                
                <Route 
                    path="/dashboard" 
                    element={
                        <ProtectedRoute>
                            <MainLayout><Dashboard /></MainLayout>
                        </ProtectedRoute>
                    } 
                />
                <Route 
                    path="/hostels" 
                    element={
                        <ProtectedRoute roles={['manager']}>
                            <MainLayout><HostelManagement /></MainLayout>
                        </ProtectedRoute>
                    } 
                />
                <Route 
                    path="/admin/institutions" 
                    element={
                        <ProtectedRoute roles={['admin']}>
                            <MainLayout><InstitutionManagement /></MainLayout>
                        </ProtectedRoute>
                    } 
                />
                <Route
                    path="/admin/stakeholders"
                    element={
                        <ProtectedRoute roles={['admin']}>
                            <MainLayout><StakeholderApproval /></MainLayout>
                        </ProtectedRoute>
                    }
                />
                <Route
                    path="/redistribution/feed"
                    element={
                        <ProtectedRoute roles={['ngo', 'orphanage']}>
                            <MainLayout><StakeholderMarketplace /></MainLayout>
                        </ProtectedRoute>
                    }
                />
                <Route
                    path="/biogas/waste"
                    element={
                        <ProtectedRoute roles={['biogas']}>
                            <MainLayout><BiogasDashboard /></MainLayout>
                        </ProtectedRoute>
                    }
                />
                
                <Route path="/" element={<Navigate to="/dashboard" />} />
            </Routes>
        </Router>
    );
}

export default App;
