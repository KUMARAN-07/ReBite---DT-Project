import React, { useEffect, useState } from 'react';
import { wasteService } from '../services/api';
import { toast, Toaster } from 'react-hot-toast';

const BiogasDashboard = () => {
    const [summary, setSummary] = useState({ pending_quantity: 0, ready_quantity: 0, ready_entries: [] });

    const load = async () => {
        try {
            const res = await wasteService.summary();
            setSummary(res.data);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Failed to load waste summary');
        }
    };

    useEffect(() => {
        load();
    }, []);

    const pickup = async (id) => {
        try {
            await wasteService.requestPickup(id);
            toast.success('Pickup marked as collected');
            load();
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Pickup request failed');
        }
    };

    return (
        <div className="p-8 max-w-5xl mx-auto space-y-6">
            <Toaster position="top-right" />
            <h1 className="text-2xl font-bold">Biogas Waste Pool</h1>
            <div className="grid grid-cols-2 gap-4">
                <div className="card p-4">
                    <p className="text-sm text-slate-500">Pending waste</p>
                    <p className="text-2xl font-bold">{summary.pending_quantity}</p>
                </div>
                <div className="card p-4">
                    <p className="text-sm text-slate-500">Ready for pickup</p>
                    <p className="text-2xl font-bold">{summary.ready_quantity}</p>
                </div>
            </div>
            <div className="space-y-3">
                {summary.ready_entries?.map((row) => (
                    <div key={row.id} className="card p-4 flex items-center justify-between">
                        <p>Waste ID {row.id} | Qty {row.quantity} | Week {row.batch_week}</p>
                        <button className="btn btn-primary" onClick={() => pickup(row.id)}>Mark Collected</button>
                    </div>
                ))}
                {!summary.ready_entries?.length ? <p className="text-slate-500">No weekly batch ready yet.</p> : null}
            </div>
        </div>
    );
};

export default BiogasDashboard;
