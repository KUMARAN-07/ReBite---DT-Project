import React, { useEffect, useState } from 'react';
import { stakeholderService } from '../services/api';
import { toast, Toaster } from 'react-hot-toast';

const StakeholderApproval = () => {
    const [items, setItems] = useState([]);
    const [loading, setLoading] = useState(false);

    const load = async () => {
        setLoading(true);
        try {
            const res = await stakeholderService.getPending();
            setItems(res.data || []);
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Failed to load stakeholders');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        load();
    }, []);

    const handleAction = async (id, approve) => {
        try {
            if (approve) await stakeholderService.approve(id);
            else await stakeholderService.reject(id);
            toast.success(approve ? 'Stakeholder approved' : 'Stakeholder rejected');
            load();
        } catch (err) {
            toast.error(err.response?.data?.detail || 'Action failed');
        }
    };

    return (
        <div className="p-8 max-w-5xl mx-auto space-y-6">
            <Toaster position="top-right" />
            <h1 className="text-2xl font-bold">Stakeholder Approval</h1>
            {loading ? <p>Loading...</p> : null}
            {!items.length ? <p className="text-slate-500">No pending stakeholder requests.</p> : null}
            {items.map((item) => (
                <div key={item.id} className="card p-4 flex items-center justify-between">
                    <div>
                        <p className="font-semibold">{item.name || item.username}</p>
                        <p className="text-sm text-slate-600">{item.role} | {item.organization_type || 'N/A'}</p>
                        <p className="text-sm text-slate-600">{item.location_address || 'No address'}</p>
                    </div>
                    <div className="flex gap-2">
                        <button className="btn btn-primary" onClick={() => handleAction(item.id, true)}>Approve</button>
                        <button className="btn btn-outline" onClick={() => handleAction(item.id, false)}>Reject</button>
                    </div>
                </div>
            ))}
        </div>
    );
};

export default StakeholderApproval;
