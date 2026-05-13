import React, { useEffect, useState } from 'react';
import { institutionService } from '../services/api';
import { ShieldCheck, CheckCircle2, AlertCircle, Loader2, Building } from 'lucide-react';
import { toast, Toaster } from 'react-hot-toast';

const InstitutionManagement = () => {
    const [institutions, setInstitutions] = useState([]);
    const [selectedInstitutionId, setSelectedInstitutionId] = useState('');
    const [fetchingInstitutions, setFetchingInstitutions] = useState(false);
    const [loading, setLoading] = useState(false);

    const loadPendingInstitutions = async () => {
        setFetchingInstitutions(true);
        try {
            const response = await institutionService.getPending();
            setInstitutions(response.data || []);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Failed to load institutions');
        } finally {
            setFetchingInstitutions(false);
        }
    };

    useEffect(() => {
        loadPendingInstitutions();
    }, []);

    const handleApprove = async (e) => {
        e.preventDefault();
        if (!selectedInstitutionId) return toast.error('Please select an institution');
        const selectedInstitution = institutions.find(
            (inst) => String(inst.id) === String(selectedInstitutionId)
        );
        setLoading(true);
        try {
            await institutionService.approve(selectedInstitutionId);
            toast.success(`Institution ${selectedInstitution?.name || selectedInstitutionId} approved successfully!`);
            setSelectedInstitutionId('');
            await loadPendingInstitutions();
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Approval failed');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="p-8 max-w-4xl mx-auto space-y-8 animate-in fade-in duration-500">
            <Toaster position="top-right" />
            
            <header className="flex items-center justify-between border-b border-slate-200 pb-6">
                <div>
                    <h1 className="text-3xl font-bold text-slate-900 flex items-center gap-3">
                        <ShieldCheck className="w-8 h-8 text-primary-600" />
                        Institution Control
                    </h1>
                    <p className="text-slate-500 mt-1">Review and approve educational institutions</p>
                </div>
            </header>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                {/* Approval Card */}
                <div className="card p-8 space-y-6 bg-white border-primary-100 shadow-xl shadow-primary-900/5">
                    <div className="flex items-center gap-3 text-primary-700">
                        <div className="w-10 h-10 bg-primary-50 rounded-full flex items-center justify-center">
                            <CheckCircle2 className="w-6 h-6" />
                        </div>
                        <h2 className="text-xl font-bold">Grant Approval</h2>
                    </div>
                    
                    <form onSubmit={handleApprove} className="space-y-4">
                        <div className="space-y-2">
                            <label className="text-sm font-semibold text-slate-700">Select Institution</label>
                            <div className="relative">
                                <Building className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                                <select
                                    className="input pl-11 py-3"
                                    value={selectedInstitutionId}
                                    onChange={(e) => setSelectedInstitutionId(e.target.value)}
                                    required
                                    disabled={fetchingInstitutions || loading}
                                >
                                    <option value="">
                                        {fetchingInstitutions ? 'Loading institutions...' : 'Choose pending institution'}
                                    </option>
                                    {institutions.map((inst) => (
                                        <option key={inst.id} value={inst.id}>
                                            {inst.name}
                                        </option>
                                    ))}
                                </select>
                            </div>
                        </div>
                        <button 
                            type="submit" 
                            className="btn btn-primary w-full py-3 flex items-center justify-center gap-2 text-lg shadow-lg shadow-primary-500/20 mt-2" 
                            disabled={loading || fetchingInstitutions || !selectedInstitutionId}
                        >
                            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : 'Confirm Approval'}
                        </button>
                    </form>
                </div>

                {/* Status/Help Card */}
                <div className="space-y-6">
                    <div className="card p-6 bg-slate-900 text-white border-none">
                        <h3 className="text-lg font-bold flex items-center gap-2 mb-4">
                            <AlertCircle className="w-5 h-5 text-orange-400" />
                            Admin Note
                        </h3>
                        <p className="text-slate-400 text-sm leading-relaxed">
                            Approving an institution allows its managers to create hostels and access the AI prediction engine. Ensure the institution details have been verified manually before proceeding.
                        </p>
                    </div>

                    <div className="bg-primary-50 rounded-2xl p-6 border border-primary-100">
                        <h4 className="text-primary-900 font-bold mb-2">Pending Requests</h4>
                        <p className="text-primary-700 text-sm mb-4">
                            You have {institutions.length} pending approval{institutions.length === 1 ? '' : 's'} at this moment.
                        </p>
                        <div className="flex items-center gap-2 text-xs font-bold text-primary-600 bg-white w-fit px-3 py-1.5 rounded-full shadow-sm">
                            <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
                            System Live
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default InstitutionManagement;
