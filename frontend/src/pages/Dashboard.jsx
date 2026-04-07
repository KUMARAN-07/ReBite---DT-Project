import React, { useState, useEffect, useRef } from 'react';
import { Line } from 'react-chartjs-2';
import { mlService, hostelService } from '../services/api';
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
    Database,
    Zap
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
    const [hostelId, setHostelId] = useState('');
    const [dashboardData, setDashboardData] = useState(null);
    const [predictionInput, setPredictionInput] = useState({ date: '', meal_type: 'Lunch', event_type: 'None' });
    const [predictionResult, setPredictionResult] = useState(null);
    const [actualInput, setActualInput] = useState({ actual_veg: '', actual_nonveg: '' });
    const [loading, setLoading] = useState(false);
    const [retraining, setRetraining] = useState(false);

    const fetchDashboard = async (id) => {
        if (!id) return;
        try {
            const response = await hostelService.getDashboard(id);
            setDashboardData(response.data);
        } catch (err) {
            toast.error("Failed to load dashboard data");
        }
    };

    const handlePredict = async (e) => {
        e.preventDefault();
        if (!hostelId) return toast.error('Please enter a Hostel ID');
        setLoading(true);
        try {
            const res = await mlService.predict({ hostel_id: hostelId, ...predictionInput });
            setPredictionResult(res.data);
            toast.success('Prediction generated!');
            fetchDashboard(hostelId);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Prediction failed');
        } finally {
            setLoading(false);
        }
    };

    const handleSubmitActual = async (e) => {
        e.preventDefault();
        if (!hostelId) return toast.error('Please enter a Hostel ID');
        setLoading(true);
        try {
            await mlService.submitActual({ 
                hostel_id: hostelId, 
                date: predictionInput.date, 
                meal_type: predictionInput.meal_type, 
                ...actualInput 
            });
            toast.success('Actual data submitted!');
            fetchDashboard(hostelId);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Submission failed');
        } finally {
            setLoading(false);
        }
    };

    const handleRetrain = async () => {
        if (!hostelId) return toast.error('Please enter a Hostel ID');
        setRetraining(true);
        try {
            await mlService.retrain(hostelId);
            toast.success('Model retrained successfully!');
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Retraining failed');
        } finally {
            setRetraining(false);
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
                        <Database className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-primary-500 transition-colors" />
                        <input 
                            type="number" 
                            className="input pl-10 w-48 bg-white" 
                            placeholder="Hostel DB ID" 
                            value={hostelId} 
                            onChange={(e) => setHostelId(e.target.value)}
                        />
                    </div>
                    <button 
                        onClick={() => fetchDashboard(hostelId)}
                        className="btn btn-primary flex items-center gap-2"
                    >
                        <Zap className="w-4 h-4" /> Load
                    </button>
                    <button 
                        onClick={handleRetrain}
                        disabled={retraining}
                        className="btn btn-outline flex items-center gap-2"
                    >
                        {retraining ? <Loader2 className="w-4 h-4 animate-spin" /> : <TrendingUp className="w-4 h-4" />}
                        Retrain
                    </button>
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
                {/* Prediction Form */}
                <div className="card p-6 space-y-6">
                    <div className="flex items-center gap-2">
                        <Calendar className="w-5 h-5 text-primary-600" />
                        <h2 className="text-lg font-bold">New Prediction</h2>
                    </div>
                    <form onSubmit={handlePredict} className="space-y-4">
                        <div className="space-y-1">
                            <label className="text-sm font-medium text-slate-700">Date</label>
                            <input type="date" className="input" value={predictionInput.date} onChange={e => setPredictionInput({...predictionInput, date: e.target.value})} required />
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
                        <button type="submit" className="btn btn-primary w-full flex items-center justify-center gap-2" disabled={loading}>
                            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Zap className="w-5 h-5" /> Predict</>}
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
                </div>

                {/* Actual Entry */}
                <div className="card p-6 space-y-6">
                    <div className="flex items-center gap-2">
                        <CheckCircle2 className="w-5 h-5 text-green-600" />
                        <h2 className="text-lg font-bold">Log Actuals</h2>
                    </div>
                    <p className="text-sm text-slate-500">Record consumption to improve future predictions</p>
                    <form onSubmit={handleSubmitActual} className="space-y-4">
                        <div className="space-y-1">
                            <label className="text-sm font-medium text-slate-700">Actual Veg</label>
                            <input type="number" className="input" placeholder="0" value={actualInput.actual_veg} onChange={e => setActualInput({...actualInput, actual_veg: e.target.value})} required />
                        </div>
                        <div className="space-y-1">
                            <label className="text-sm font-medium text-slate-700">Actual Non-Veg</label>
                            <input type="number" className="input" placeholder="0" value={actualInput.actual_nonveg} onChange={e => setActualInput({...actualInput, actual_nonveg: e.target.value})} required />
                        </div>
                        <button type="submit" className="btn bg-green-600 text-white hover:bg-green-700 w-full flex items-center justify-center gap-2 mt-4 shadow-lg shadow-green-900/10" disabled={loading}>
                            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><ArrowRight className="w-5 h-5" /> Submit Log</>}
                        </button>
                    </form>
                </div>

                {/* Trend Chart */}
                <div className="lg:col-span-3 card p-6">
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
