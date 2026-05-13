import React, { useEffect, useState } from 'react';
import { hostelService, institutionService, mlService } from '../services/api';
import { Building2, Plus, Upload, Database, Loader2, Info, Sparkles, CheckCircle2 } from 'lucide-react';
import { toast, Toaster } from 'react-hot-toast';

const HostelManagement = () => {
    const [hostelData, setHostelData] = useState({ name: '', hostel_id_str: '' });
    const [csvFile, setCsvFile] = useState(null);
    const [institutions, setInstitutions] = useState([]);
    const [hostels, setHostels] = useState([]);
    const [selectedInstitutionId, setSelectedInstitutionId] = useState('');
    const [selectedHostelId, setSelectedHostelId] = useState('');
    const [loading, setLoading] = useState(false);
    const [loadingInstitutions, setLoadingInstitutions] = useState(false);
    const [loadingHostels, setLoadingHostels] = useState(false);

    const loadInstitutions = async () => {
        setLoadingInstitutions(true);
        try {
            const response = await institutionService.getApproved();
            setInstitutions(response.data || []);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Failed to load institutions');
        } finally {
            setLoadingInstitutions(false);
        }
    };

    const loadHostels = async (institutionId, preferredHostelId = '') => {
        if (!institutionId) {
            setHostels([]);
            setSelectedHostelId('');
            return;
        }
        setLoadingHostels(true);
        try {
            const response = await hostelService.getByInstitution(institutionId);
            const list = response.data || [];
            setHostels(list);
            if (preferredHostelId) {
                setSelectedHostelId(String(preferredHostelId));
            } else if (!list.find((h) => String(h.id) === String(selectedHostelId))) {
                setSelectedHostelId(list.length ? String(list[0].id) : '');
            }
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Failed to load hostels');
            setHostels([]);
            setSelectedHostelId('');
        } finally {
            setLoadingHostels(false);
        }
    };

    useEffect(() => {
        loadInstitutions();
    }, []);

    useEffect(() => {
        if (institutions.length && !selectedInstitutionId) {
            setSelectedInstitutionId(String(institutions[0].id));
        }
    }, [institutions, selectedInstitutionId]);

    useEffect(() => {
        loadHostels(selectedInstitutionId);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [selectedInstitutionId]);

    const handleCreateHostel = async (e) => {
        e.preventDefault();
        setLoading(true);
        try {
            const res = await hostelService.create(hostelData);
            toast.success(`Hostel created! ID: ${res.data.hostel_id}`);
            setHostelData({ name: '', hostel_id_str: '' });
            await loadHostels(selectedInstitutionId, res.data.hostel_id);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Failed to create hostel');
        } finally {
            setLoading(false);
        }
    };

    const handleUploadCsv = async (e, useSample = false) => {
        if (e) e.preventDefault();
        if (!useSample && !csvFile) return toast.error('Please select a CSV file');
        if (!selectedInstitutionId) return toast.error('Please select an institution');
        if (!selectedHostelId) return toast.error('Please select a hostel');
        
        setLoading(true);
        try {
            await mlService.trainInitial(selectedHostelId, useSample ? null : csvFile, useSample);
            toast.success('Training complete! Models are now live.');
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Training failed');
        } finally {
            setLoading(false);
        }
    };

    const fillSampleHostel = () => {
        setHostelData({ name: 'Nilgiri Boys Hostel', hostel_id_str: 'H1' });
        toast.success('Sample data filled');
    };

    return (
        <div className="p-8 max-w-6xl mx-auto space-y-8 animate-in fade-in duration-500">
            <Toaster position="top-right" />
            
            <header className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-6">
                <div>
                    <h1 className="text-3xl font-bold text-slate-900 flex items-center gap-3">
                        <Building2 className="w-8 h-8 text-primary-600" />
                        Hostel Management
                    </h1>
                    <p className="text-slate-500 mt-1">Configure your hostel buildings and initialize AI models</p>
                </div>
                <button 
                    onClick={fillSampleHostel}
                    className="btn btn-outline flex items-center gap-2 text-sm"
                >
                    <Sparkles className="w-4 h-4 text-orange-500" />
                    Fill Sample Data
                </button>
            </header>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Create Hostel Section */}
                <div className="card p-8 space-y-6">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-primary-50 rounded-xl flex items-center justify-center text-primary-600">
                            <Plus className="w-6 h-6" />
                        </div>
                        <h2 className="text-xl font-bold">Register New Building</h2>
                    </div>
                    
                    <form onSubmit={handleCreateHostel} className="space-y-4">
                        <div className="space-y-1">
                            <label className="text-sm font-semibold text-slate-700">Display Name</label>
                            <input 
                                type="text" 
                                className="input" 
                                placeholder="e.g. Kaveri Girls Hostel"
                                value={hostelData.name} 
                                onChange={(e) => setHostelData({...hostelData, name: e.target.value})} 
                                required 
                            />
                        </div>
                        <div className="space-y-1">
                            <label className="text-sm font-semibold text-slate-700">Hostel Identifier (Unique String)</label>
                            <input 
                                type="text" 
                                className="input" 
                                placeholder="e.g. H2"
                                value={hostelData.hostel_id_str} 
                                onChange={(e) => setHostelData({...hostelData, hostel_id_str: e.target.value})} 
                                required 
                            />
                        </div>
                        <button type="submit" className="btn btn-primary w-full py-3 shadow-lg shadow-primary-500/20" disabled={loading}>
                            {loading ? <Loader2 className="w-5 h-5 animate-spin mx-auto" /> : 'Create Hostel Building'}
                        </button>
                    </form>
                </div>

                {/* Initial Training Section */}
                <div className="card p-8 space-y-6 bg-slate-50 border-dashed border-2 border-slate-300">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 bg-indigo-50 rounded-xl flex items-center justify-center text-indigo-600">
                                <Upload className="w-6 h-6" />
                            </div>
                            <h2 className="text-xl font-bold">Initialize AI Model</h2>
                        </div>
                        <button 
                            className="btn bg-indigo-600 text-white hover:bg-indigo-700 text-xs py-1.5 flex items-center gap-2" 
                            onClick={() => handleUploadCsv(null, true)} 
                            disabled={loading || !selectedInstitutionId || !selectedHostelId}
                        >
                            <Database className="w-3.5 h-3.5" /> Use Demo Dataset
                        </button>
                    </div>

                    <div className="bg-white p-4 rounded-xl border border-slate-200">
                        <div className="flex items-start gap-3">
                            <Info className="w-5 h-5 text-indigo-500 mt-0.5" />
                            <div className="text-xs text-slate-600 space-y-1">
                                <p className="font-bold text-slate-800 uppercase tracking-wider">Required Data Schema</p>
                                <p>Date, HostelID, MealType, EventType, ActualVeg, ActualNonVeg</p>
                            </div>
                        </div>
                    </div>

                    <form onSubmit={(e) => handleUploadCsv(e, false)} className="space-y-4">
                        <div className="space-y-1">
                            <label className="text-sm font-semibold text-slate-700">Institution</label>
                            <select
                                className="input bg-white"
                                value={selectedInstitutionId}
                                onChange={(e) => setSelectedInstitutionId(e.target.value)}
                                disabled={loading || loadingInstitutions}
                                required
                            >
                                <option value="">
                                    {loadingInstitutions ? 'Loading institutions...' : 'Select institution'}
                                </option>
                                {institutions.map((institution) => (
                                    <option key={institution.id} value={institution.id}>
                                        {institution.name}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <div className="space-y-1">
                            <label className="text-sm font-semibold text-slate-700">Hostel</label>
                            <select
                                className="input bg-white"
                                value={selectedHostelId}
                                onChange={(e) => setSelectedHostelId(e.target.value)}
                                disabled={loading || loadingHostels || !selectedInstitutionId}
                                required
                            >
                                <option value="">
                                    {loadingHostels ? 'Loading hostels...' : 'Select hostel'}
                                </option>
                                {hostels.map((hostel) => (
                                    <option key={hostel.id} value={hostel.id}>
                                        {hostel.name}
                                    </option>
                                ))}
                            </select>
                        </div>
                        
                        <div className="space-y-1">
                            <label className="text-sm font-semibold text-slate-700">Historical Dataset</label>
                            <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-slate-300 border-dashed rounded-xl cursor-pointer bg-white hover:bg-slate-50 transition-colors">
                                <div className="flex flex-col items-center justify-center pt-5 pb-6">
                                    <Upload className="w-8 h-8 mb-3 text-slate-400" />
                                    <p className="mb-2 text-sm text-slate-500"><span className="font-semibold">Click to upload</span> or drag and drop</p>
                                    <p className="text-xs text-slate-400">{csvFile ? csvFile.name : 'CSV or Excel (.xls/.xlsx) (MAX. 5MB)'}</p>
                                </div>
                                <input 
                                    type="file" 
                                    className="hidden" 
                                    accept=".csv,.xls,.xlsx"
                                    onChange={(e) => setCsvFile(e.target.files[0])} 
                                />
                            </label>
                        </div>

                        <button
                            type="submit"
                            className="btn bg-indigo-600 text-white hover:bg-indigo-700 w-full py-3 flex items-center justify-center gap-2 shadow-lg shadow-indigo-900/10"
                            disabled={loading || !selectedInstitutionId || !selectedHostelId}
                        >
                            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><CheckCircle2 className="w-5 h-5" /> Start Initial Training</>}
                        </button>
                    </form>
                </div>
            </div>
        </div>
    );
};

export default HostelManagement;
