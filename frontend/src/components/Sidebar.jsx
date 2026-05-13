import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { LayoutDashboard, Building2, UserCog, LogOut, Info, HandHelping, Recycle } from 'lucide-react';
import { cn } from '../services/utils';
import { authService } from '../services/api';

const Sidebar = () => {
  const navigate = useNavigate();
  const role = localStorage.getItem('role');

  const navItems = [
    { name: 'Dashboard', icon: LayoutDashboard, path: '/dashboard' },
    { name: 'Hostels', icon: Building2, path: '/hostels', roles: ['manager'] },
    { name: 'Institutions', icon: UserCog, path: '/admin/institutions', roles: ['admin'] },
    { name: 'Stakeholders', icon: UserCog, path: '/admin/stakeholders', roles: ['admin'] },
    { name: 'Redistribution Feed', icon: HandHelping, path: '/redistribution/feed', roles: ['ngo', 'orphanage'] },
    { name: 'Biogas Waste', icon: Recycle, path: '/biogas/waste', roles: ['biogas'] },
  ];

  const handleLogout = () => {
    authService.logout();
    navigate('/login');
  };

  return (
    <aside className="w-64 bg-slate-900 text-slate-300 h-screen sticky top-0 flex flex-col shadow-xl">
      <div className="p-6 border-b border-slate-800">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <div className="w-8 h-8 bg-primary-500 rounded-lg flex items-center justify-center">
            <Info className="text-white w-5 h-5" />
          </div>
          Hostel Food AI
        </h1>
      </div>

      <nav className="flex-1 p-4 space-y-2 mt-4">
        {navItems.map((item) => {
          if (item.roles && !item.roles.includes(role)) return null;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 px-4 py-3 rounded-lg transition-all duration-200 hover:bg-slate-800 group",
                  isActive ? "bg-primary-600 text-white shadow-lg shadow-primary-900/20" : "text-slate-400"
                )
              }
            >
              <item.icon className="w-5 h-5 group-hover:scale-110 transition-transform" />
              <span className="font-medium">{item.name}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="p-4 border-t border-slate-800">
        <div className="px-4 py-3 bg-slate-800/50 rounded-xl mb-4">
          <p className="text-xs text-slate-500 uppercase font-bold tracking-wider">Signed in as</p>
          <p className="text-sm font-medium text-slate-200 truncate capitalize">{role} Mode</p>
        </div>
        <button
          onClick={handleLogout}
          className="flex items-center gap-3 w-full px-4 py-3 rounded-lg text-red-400 hover:bg-red-500/10 transition-colors group"
        >
          <LogOut className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          <span className="font-medium">Logout</span>
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
