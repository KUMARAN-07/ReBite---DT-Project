import React, { useState, useEffect } from 'react';
import { Line } from 'react-chartjs-2';
import { mlService, hostelService, institutionService, redistributionService } from '../services/api';
import { 
    Chart as ChartJS, 
    CategoryScale, 
    LinearScale, 
    PointElement, 
    LineElement, 
    BarElement,
    Title, 
    Tooltip, 
    Legend,
    Filler
} from 'chart.js';
import { 
    TrendingUp,
    Users, 
    Calendar, 
    ArrowRight, 
    CheckCircle2, 
    AlertCircle,
    Loader2,
    Building2,
    Home,
    Zap,
    Clock3
} from 'lucide-react';
import { toast, Toaster } from 'react-hot-toast';

ChartJS.register(
    CategoryScale,
    LinearScale,
    PointElement,
    LineElement,
    BarElement,
    Title,
    Tooltip,
    Legend,
    Filler
);

const StatCard = ({ title, value, icon: Icon, color }) => (
    <div className="card p-6 flex items-center gap-4 group hover:border-primary-500 transition-colors">
        <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${color} group-hover:scale-110 transition-transform`}>
            <Icon className="w-6 h-6" />
        </div>
        <div>
            <p className="text-sm font-medium text-slate-500">{title}</p>
            <h3 className="text-2xl font-bold text-slate-900">{value || '--'}</h3>
        </div>
    </div>
);

const Dashboard = () => {
    const [selectedInstitutionId, setSelectedInstitutionId] = useState('');
    const [selectedHostelId, setSelectedHostelId] = useState('');
    const [institutions, setInstitutions] = useState([]);
    const [hostels, setHostels] = useState([]);
    const [dashboardData, setDashboardData] = useState(null);
    const [predictionInput, setPredictionInput] = useState({ date: '', meal_type: 'Lunch', event_type: 'None', cooking_start_time: '', cooking_end_time: '' });
    const [predictionResult, setPredictionResult] = useState(null);
    const [pendingLogs, setPendingLogs] = useState([]);
    const [actualInputs, setActualInputs] = useState({});
    const [verificationEntries, setVerificationEntries] = useState([]);
    const [loading, setLoading] = useState(false);
    const [loadingInstitutions, setLoadingInstitutions] = useState(false);
    const [loadingHostels, setLoadingHostels] = useState(false);

    const fetchDashboard = async (hostelId) => {
        if (!hostelId) return;
        try {
            const response = await hostelService.getDashboard(hostelId);
            setDashboardData(response.data);
        } catch (err) {
            toast.error("Failed to load dashboard data");
        }
    };

    const fetchPendingLogs = async (hostelId) => {
        if (!hostelId) return;
        try {
            const response = await mlService.getPending(hostelId);
            setPendingLogs(response.data || []);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Failed to load pending meals');
        }
    };

    const refreshMealLifecycleData = async (hostelId) => {
        await Promise.all([fetchDashboard(hostelId), fetchPendingLogs(hostelId), fetchVerificationEntries()]);
    };

    const fetchVerificationEntries = async () => {
        try {
            const response = await redistributionService.pendingVerification();
            setVerificationEntries(response.data || []);
        } catch (err) {
            // non-manager roles may not have access
        }
    };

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
            setDashboardData(null);
            setPendingLogs([]);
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
            setDashboardData(null);
            setPendingLogs([]);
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

    useEffect(() => {
        if (!selectedHostelId) {
            setDashboardData(null);
            setPendingLogs([]);
            return;
        }
        // Auto-load dashboard/model context whenever hostel changes.
        refreshMealLifecycleData(selectedHostelId);
    }, [selectedHostelId]);

    const getTodayAndTomorrowBounds = () => {
        const now = new Date();
        const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        const tomorrow = new Date(today);
        tomorrow.setDate(today.getDate() + 1);
        const fmt = (d) => d.toISOString().split('T')[0];
        return { minDate: fmt(today), maxDate: fmt(tomorrow) };
    };

    const { minDate, maxDate } = getTodayAndTomorrowBounds();

    const handlePredict = async (e) => {
        e.preventDefault();
        if (!selectedInstitutionId) return toast.error('Please select an institution');
        if (!selectedHostelId) return toast.error('Please select a hostel');
        if (!predictionInput.date) return toast.error('Please select a date');
        if (predictionInput.date < minDate || predictionInput.date > maxDate) {
            return toast.error('Prediction is allowed only for today or tomorrow');
        }
        setLoading(true);
        try {
            const res = await mlService.predict({ hostel_id: selectedHostelId, ...predictionInput });
            setPredictionResult(res.data);
            toast.success('Prediction generated!');
            refreshMealLifecycleData(selectedHostelId);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Prediction failed');
        } finally {
            setLoading(false);
        }
    };

    const handleSubmitActual = async (mealLogId) => {
        if (!selectedInstitutionId) return toast.error('Please select an institution');
        if (!selectedHostelId) return toast.error('Please select a hostel');
        const input = actualInputs[mealLogId] || { actual_veg: '', actual_nonveg: '' };
        if (input.actual_veg === '' || input.actual_nonveg === '') {
            return toast.error('Please enter both actual veg and non-veg values');
        }
        setLoading(true);
        try {
            await mlService.submitActual({ 
                hostel_id: selectedHostelId, 
                meal_log_id: mealLogId,
                actual_veg: input.actual_veg,
                actual_nonveg: input.actual_nonveg,
                leftover_quantity: Number(input.leftover_quantity || 0),
                contamination_flag: Boolean(input.contamination_flag),
                cooking_end_time: input.cooking_end_time || undefined
            });
            toast.success('Meal moved to completed state');
            setActualInputs((prev) => {
                const next = { ...prev };
                delete next[mealLogId];
                return next;
            });
            refreshMealLifecycleData(selectedHostelId);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Submission failed');
        } finally {
            setLoading(false);
        }
    };

    const handleVerification = async (entryId, approve) => {
        try {
            await redistributionService.verify(entryId, approve);
            toast.success(approve ? 'Marked as edible and published' : 'Marked non-edible and moved to waste');
            fetchVerificationEntries();
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Verification failed');
        }
    };

    const lineChartData = {
        labels: dashboardData?.history.map(h => `${h.date.split('-')[2]} ${h.meal.charAt(0)}`).reverse() || [],
        datasets: [
            {
                label: 'Predicted Veg',
                data: dashboardData?.history.map(h => h.predicted.veg).reverse() || [],
                borderColor: '#0ea5e9',
                backgroundColor: 'rgba(14, 165, 233, 0.1)',
                fill: true,
                tension: 0.4
            },
            {
                label: 'Actual Veg',
                data: dashboardData?.history.map(h => h.actual?.veg || 0).reverse() || [],
                borderColor: '#ef4444',
                borderDash: [5, 5],
                tension: 0.4
            }
        ]
    };

    const chartOptions = {
        responsive: true,
        plugins: {
            legend: { position: 'top', labels: { usePointStyle: true, font: { family: 'Inter' } } },
            tooltip: { backgroundColor: '#1e293b', padding: 12, titleFont: { size: 14 } }
        },
        scales: {
            y: { beginAtZero: true, grid: { color: '#f1f5f9' } },
            x: { grid: { display: false } }
        }
    };

    return (
        <div className="p-8 max-w-7xl mx-auto space-y-8 animate-in fade-in duration-500">
            <Toaster position="top-right" />
            
            <header className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <h1 className="text-3xl font-bold text-slate-900">Dashboard</h1>
                    <p className="text-slate-500">Monitor and predict food consumption patterns</p>
                </div>
                <div className="flex items-center gap-3">
                    <div className="relative group">
                        <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-primary-500 transition-colors" />
                        <select
                            className="input pl-10 w-56 bg-white"
                            value={selectedInstitutionId}
                            onChange={(e) => setSelectedInstitutionId(e.target.value)}
                            disabled={loadingInstitutions}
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
                    <div className="relative group">
                        <Home className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-primary-500 transition-colors" />
                        <select
                            className="input pl-10 w-56 bg-white"
                            value={selectedHostelId}
                            onChange={(e) => setSelectedHostelId(e.target.value)}
                            disabled={loadingHostels || !selectedInstitutionId}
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
                </div>
            </header>

            {/* KPI Section */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <StatCard 
                    title="Pred. Veg" 
                    value={predictionResult?.PredictedVeg} 
                    icon={Users} 
                    color="bg-primary-100 text-primary-600" 
                />
                <StatCard 
                    title="Pred. Non-Veg" 
                    value={predictionResult?.PredictedNonVeg} 
                    icon={TrendingUp} 
                    color="bg-orange-100 text-orange-600" 
                />
                <StatCard 
                    title="Last Actual Veg" 
                    value={dashboardData?.history[0]?.actual?.veg} 
                    icon={CheckCircle2} 
                    color="bg-green-100 text-green-600" 
                />
                <StatCard 
                    title="Last Actual NV" 
                    value={dashboardData?.history[0]?.actual?.nonveg} 
                    icon={AlertCircle} 
                    color="bg-red-100 text-red-600" 
                />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* Unified Meal Lifecycle */}
                <div className="card p-6 space-y-6 lg:col-span-1">
                    <div className="flex items-center gap-2">
                        <Calendar className="w-5 h-5 text-primary-600" />
                        <h2 className="text-lg font-bold">Meal Lifecycle</h2>
                    </div>
                    <p className="text-sm text-slate-500">Prediction creates a pending meal. Submit actuals to complete it.</p>
                    <form onSubmit={handlePredict} className="space-y-4 border-b border-slate-200 pb-5">
                        <div className="space-y-1">
                            <label className="text-sm font-medium text-slate-700">Date</label>
                            <input
                                type="date"
                                className="input"
                                min={minDate}
                                max={maxDate}
                                value={predictionInput.date}
                                onChange={e => setPredictionInput({...predictionInput, date: e.target.value})}
                                required
                            />
                        </div>
                        <div className="space-y-1">
                            <label className="text-sm font-medium text-slate-700">Meal Type</label>
                            <select className="input" value={predictionInput.meal_type} onChange={e => setPredictionInput({...predictionInput, meal_type: e.target.value})}>
                                <option value="Breakfast">Breakfast</option>
                                <option value="Lunch">Lunch</option>
                                <option value="Dinner">Dinner</option>
                            </select>
                        </div>
                        <div className="space-y-1">
                            <label className="text-sm font-medium text-slate-700">Event</label>
                            <select className="input" value={predictionInput.event_type} onChange={e => setPredictionInput({...predictionInput, event_type: e.target.value})}>
                                <option value="None">None</option>
                                <option value="Exam">Exam</option>
                                <option value="Holiday">Holiday</option>
                                <option value="Special Menu">Special Menu</option>
                            </select>
                        </div>
                        <div className="space-y-1">
                            <label className="text-sm font-medium text-slate-700">Cooking Start (optional)</label>
                            <input
                                type="datetime-local"
                                className="input"
                                value={predictionInput.cooking_start_time}
                                onChange={e => setPredictionInput({...predictionInput, cooking_start_time: e.target.value})}
                            />
                        </div>
                        <div className="space-y-1">
                            <label className="text-sm font-medium text-slate-700">Cooking End (optional)</label>
                            <input
                                type="datetime-local"
                                className="input"
                                value={predictionInput.cooking_end_time}
                                onChange={e => setPredictionInput({...predictionInput, cooking_end_time: e.target.value})}
                            />
                        </div>
                        <button
                            type="submit"
                            className="btn btn-primary w-full flex items-center justify-center gap-2"
                            disabled={loading || !selectedInstitutionId || !selectedHostelId}
                        >
                            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Zap className="w-5 h-5" /> Create Prediction</>}
                        </button>
                    </form>

                    {predictionResult && (
                        <div className="bg-primary-50 border border-primary-100 p-4 rounded-xl space-y-2 animate-in zoom-in-95 duration-200">
                            <p className="text-sm font-medium text-primary-800">Results for {predictionInput.meal_type}</p>
                            <div className="flex justify-between items-end">
                                <div>
                                    <p className="text-xs text-primary-600 font-bold uppercase">Veg</p>
                                    <p className="text-2xl font-bold text-primary-950">{predictionResult.PredictedVeg}</p>
                                </div>
                                <div className="text-right">
                                    <p className="text-xs text-primary-600 font-bold uppercase">Non-Veg</p>
                                    <p className="text-2xl font-bold text-primary-950">{predictionResult.PredictedNonVeg}</p>
                                </div>
                            </div>
                        </div>
                    )}

                    <div className="space-y-3">
                        <div className="flex items-center gap-2">
                            <Clock3 className="w-5 h-5 text-amber-600" />
                            <h3 className="font-semibold text-slate-900">Pending Actual Entry</h3>
                        </div>
                        {!pendingLogs.length ? (
                            <p className="text-sm text-slate-500">No pending meals. Create a prediction to start lifecycle.</p>
                        ) : (
                            pendingLogs.map((log) => (
                                <div key={log.id} className="border border-amber-200 bg-amber-50 rounded-xl p-3 space-y-3">
                                    <div className="flex items-center justify-between">
                                        <p className="text-sm font-semibold text-slate-900">{log.date} - {log.meal_type}</p>
                                        <span className="text-xs px-2 py-0.5 rounded-full bg-amber-200 text-amber-900">
                                            {log.status}
                                        </span>
                                    </div>
                                    <p className="text-xs text-slate-600">
                                        Predicted Veg: <strong>{log.predicted_veg}</strong> | Predicted Non-Veg: <strong>{log.predicted_nonveg}</strong>
                                    </p>
                                    <div className="grid grid-cols-2 gap-2">
                                        <input
                                            type="number"
                                            className="input"
                                            placeholder="Actual Veg"
                                            value={actualInputs[log.id]?.actual_veg ?? ''}
                                            onChange={(e) =>
                                                setActualInputs((prev) => ({
                                                    ...prev,
                                                    [log.id]: {
                                                        ...prev[log.id],
                                                        actual_veg: e.target.value
                                                    }
                                                }))
                                            }
                                        />
                                        <input
                                            type="number"
                                            className="input"
                                            placeholder="Actual Non-Veg"
                                            value={actualInputs[log.id]?.actual_nonveg ?? ''}
                                            onChange={(e) =>
                                                setActualInputs((prev) => ({
                                                    ...prev,
                                                    [log.id]: {
                                                        ...prev[log.id],
                                                        actual_nonveg: e.target.value
                                                    }
                                                }))
                                            }
                                        />
                                        <input
                                            type="number"
                                            className="input"
                                            placeholder="Leftover Qty"
                                            value={actualInputs[log.id]?.leftover_quantity ?? ''}
                                            onChange={(e) =>
                                                setActualInputs((prev) => ({
                                                    ...prev,
                                                    [log.id]: {
                                                        ...prev[log.id],
                                                        leftover_quantity: e.target.value
                                                    }
                                                }))
                                            }
                                        />
                                        <input
                                            type="datetime-local"
                                            className="input"
                                            placeholder="Cooking End Time"
                                            value={actualInputs[log.id]?.cooking_end_time ?? ''}
                                            onChange={(e) =>
                                                setActualInputs((prev) => ({
                                                    ...prev,
                                                    [log.id]: {
                                                        ...prev[log.id],
                                                        cooking_end_time: e.target.value
                                                    }
                                                }))
                                            }
                                        />
                                    </div>
                                    <label className="flex items-center gap-2 text-xs text-slate-700">
                                        <input
                                            type="checkbox"
                                            checked={Boolean(actualInputs[log.id]?.contamination_flag)}
                                            onChange={(e) =>
                                                setActualInputs((prev) => ({
                                                    ...prev,
                                                    [log.id]: {
                                                        ...prev[log.id],
                                                        contamination_flag: e.target.checked
                                                    }
                                                }))
                                            }
                                        />
                                        Contamination observed
                                    </label>
                                    <button
                                        type="button"
                                        className="btn bg-green-600 text-white hover:bg-green-700 w-full flex items-center justify-center gap-2"
                                        onClick={() => handleSubmitActual(log.id)}
                                        disabled={loading || !selectedInstitutionId || !selectedHostelId}
                                    >
                                        {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <><ArrowRight className="w-4 h-4" /> Submit Actual</>}
                                    </button>
                                </div>
                            ))
                        )}
                    </div>
                    <div className="space-y-2 border-t border-slate-200 pt-4">
                        <h3 className="font-semibold text-slate-900">Manual Verification Required</h3>
                        {!verificationEntries.length ? (
                            <p className="text-sm text-slate-500">No entries awaiting manager verification.</p>
                        ) : verificationEntries.map((entry) => (
                            <div key={entry.id} className="border rounded-lg p-3 bg-blue-50 border-blue-200">
                                <p className="text-sm font-medium">{entry.date} - {entry.meal_type} | Leftover: {entry.leftover_quantity}</p>
                                <div className="flex gap-2 mt-2">
                                    <button className="btn btn-primary" type="button" onClick={() => handleVerification(entry.id, true)}>Approve</button>
                                    <button className="btn btn-outline" type="button" onClick={() => handleVerification(entry.id, false)}>Reject</button>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Trend Chart */}
                <div className="lg:col-span-2 card p-6">
                    <div className="flex items-center justify-between mb-6">
                        <h2 className="text-lg font-bold">Consumption Trend</h2>
                        <div className="flex items-center gap-4 text-xs">
                            <div className="flex items-center gap-1"><span className="w-3 h-3 bg-primary-500 rounded-full"></span> Predicted</div>
                            <div className="flex items-center gap-1"><span className="w-3 h-3 bg-red-500 rounded-full border-2 border-white"></span> Actual</div>
                        </div>
                    </div>
                    <div className="h-[400px]">
                        <Line data={lineChartData} options={chartOptions} />
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Dashboard;
