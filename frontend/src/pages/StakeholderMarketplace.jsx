import React, { useEffect, useState } from 'react';
import { redistributionService } from '../services/api';
import { toast, Toaster } from 'react-hot-toast';

const StakeholderMarketplace = () => {
    const [entries, setEntries] = useState([]);

    const load = async () => {
        try {
            const res = await redistributionService.available();
            setEntries(res.data || []);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Failed to load available food');
        }
    };

    useEffect(() => {
        load();
    }, []);

    const claim = async (id) => {
        try {
            await redistributionService.claim(id);
            toast.success('Food claimed successfully');
            load();
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Claim failed');
        }
    };

    return (
        <div className="p-8 max-w-5xl mx-auto space-y-6">
            <Toaster position="top-right" />
            <h1 className="text-2xl font-bold">Edible Redistribution Feed</h1>
            {!entries.length ? <p className="text-slate-500">No edible entries currently available.</p> : null}
            {entries.map((entry) => (
                <div key={entry.id} className="card p-4 flex items-center justify-between">
                    <div>
                        <p className="font-semibold">{entry.date} - {entry.meal_type}</p>
                        <p className="text-sm text-slate-600">Quantity: {entry.leftover_quantity}</p>
                        <p className="text-xs text-slate-500">Cooking end: {entry.cooking_end_time}</p>
                    </div>
                    <button className="btn btn-primary" onClick={() => claim(entry.id)}>Accept Food</button>
                </div>
            ))}
        </div>
    );
};

export default StakeholderMarketplace;
