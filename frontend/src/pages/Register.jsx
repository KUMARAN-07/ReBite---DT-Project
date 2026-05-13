import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { authService } from '../services/api';
import { UserPlus, User, Lock, Building, ShieldCheck, Loader2, Sparkles, ArrowLeft } from 'lucide-react';
import { toast, Toaster } from 'react-hot-toast';

const Register = () => {
    const [formData, setFormData] = useState({
        username: '',
        password: '',
        role: 'manager',
        institution_name: '',
        name: '',
        organization_type: '',
        location_address: '',
        contact_email: '',
        phone: '',
        capacity: ''
    });
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        try {
            await authService.register(formData);
            toast.success('Registration successful! Please login.');
            setTimeout(() => navigate('/login'), 2000);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Registration failed');
        } finally {
            setLoading(false);
        }
    };

    const fillSampleData = () => {
        setFormData({
            username: 'manager_demo',
            password: 'manager123',
            role: 'manager',
            institution_name: 'Demo University'
        });
        toast.success('Sample data filled!');
    };

    return (
        <div className="min-h-screen bg-slate-50 flex items-center justify-center p-6 bg-[radial-gradient(#e2e8f0_1px,transparent_1px)] [background-size:16px_16px]">
            <Toaster position="top-right" />
            <div className="w-full max-w-lg space-y-8 animate-in fade-in zoom-in-95 duration-500">
                <div className="text-center space-y-2">
                    <div className="w-16 h-16 bg-primary-600 rounded-2xl flex items-center justify-center mx-auto shadow-xl shadow-primary-500/20 -rotate-3">
                        <UserPlus className="text-white w-8 h-8" />
                    </div>
                    <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Create Account</h1>
                    <p className="text-slate-500 font-medium">Join the predictive dining revolution</p>
                </div>

                <div className="card p-8 shadow-2xl shadow-slate-200">
                    <div className="flex justify-between items-center mb-8">
                        <h2 className="text-xl font-bold text-slate-800">Registration</h2>
                        <button 
                            onClick={fillSampleData}
                            className="text-xs font-bold text-primary-600 hover:text-primary-700 bg-primary-50 px-3 py-1.5 rounded-full flex items-center gap-1.5 transition-colors"
                        >
                            <Sparkles className="w-3 h-3" />
                            Fill Sample
                        </button>
                    </div>

                    <form onSubmit={handleSubmit} className="space-y-5">
                        <div className="space-y-2">
                            <label className="text-sm font-semibold text-slate-700 ml-1">Username</label>
                            <div className="relative group">
                                <User className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400 group-focus-within:text-primary-500 transition-colors" />
                                <input 
                                    type="text" 
                                    className="input pl-11 bg-slate-50 border-slate-200" 
                                    placeholder="Choose a username"
                                    value={formData.username} 
                                    onChange={(e) => setFormData({...formData, username: e.target.value})} 
                                    required 
                                />
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="text-sm font-semibold text-slate-700 ml-1">Password</label>
                            <div className="relative group">
                                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400 group-focus-within:text-primary-500 transition-colors" />
                                <input 
                                    type="password" 
                                    className="input pl-11 bg-slate-50 border-slate-200" 
                                    placeholder="••••••••"
                                    value={formData.password} 
                                    onChange={(e) => setFormData({...formData, password: e.target.value})} 
                                    required 
                                />
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <div className="space-y-2">
                                <label className="text-sm font-semibold text-slate-700 ml-1">Access Role</label>
                                <div className="relative group">
                                    <ShieldCheck className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400 group-focus-within:text-primary-500 transition-colors" />
                                    <select 
                                        className="input pl-11 bg-slate-50 border-slate-200 appearance-none" 
                                        value={formData.role} 
                                        onChange={(e) => setFormData({...formData, role: e.target.value})}
                                    >
                                        <option value="manager">Manager</option>
                                        <option value="admin">System Admin</option>
                                        <option value="ngo">NGO</option>
                                        <option value="orphanage">Orphanage</option>
                                        <option value="biogas">Biogas Plant</option>
                                    </select>
                                </div>
                            </div>

                            {formData.role === 'manager' && (
                                <div className="space-y-2 animate-in slide-in-from-right-4 duration-300">
                                    <label className="text-sm font-semibold text-slate-700 ml-1">Institution</label>
                                    <div className="relative group">
                                        <Building className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400 group-focus-within:text-primary-500 transition-colors" />
                                        <input 
                                            type="text" 
                                            className="input pl-11 bg-slate-50 border-slate-200" 
                                            placeholder="University Name"
                                            value={formData.institution_name} 
                                            onChange={(e) => setFormData({...formData, institution_name: e.target.value})} 
                                            required={formData.role === 'manager'}
                                        />
                                    </div>
                                </div>
                            )}
                        </div>

                        {['ngo', 'orphanage', 'biogas'].includes(formData.role) && (
                            <div className="space-y-3 animate-in slide-in-from-right-4 duration-300">
                                <input className="input" placeholder="Organization Name" value={formData.name} onChange={(e) => setFormData({...formData, name: e.target.value})} required />
                                <input className="input" placeholder="Organization Type" value={formData.organization_type} onChange={(e) => setFormData({...formData, organization_type: e.target.value})} required />
                                <input className="input" placeholder="Address / Location" value={formData.location_address} onChange={(e) => setFormData({...formData, location_address: e.target.value})} required />
                                <input className="input" placeholder="Contact Email" value={formData.contact_email} onChange={(e) => setFormData({...formData, contact_email: e.target.value})} required />
                                <input className="input" placeholder="Phone" value={formData.phone} onChange={(e) => setFormData({...formData, phone: e.target.value})} required />
                                <input className="input" type="number" placeholder="Capacity (optional)" value={formData.capacity} onChange={(e) => setFormData({...formData, capacity: e.target.value})} />
                            </div>
                        )}

                        <button 
                            type="submit" 
                            className="btn btn-primary w-full py-3 flex items-center justify-center gap-2 text-lg shadow-lg shadow-primary-500/30 mt-4" 
                            disabled={loading}
                        >
                            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <>Get Started <ArrowLeft className="w-5 h-5 rotate-180" /></>}
                        </button>
                    </form>

                    <div className="mt-8 text-center pt-6 border-t border-slate-100">
                        <p className="text-slate-500 text-sm">
                            Already have an account? {' '}
                            <Link to="/login" className="text-primary-600 font-bold hover:underline">Sign In</Link>
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Register;
