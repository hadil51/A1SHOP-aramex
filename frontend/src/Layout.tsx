import { NavLink, Outlet } from "react-router-dom";

const links = [
  { to: "/", label: "Dashboard" },
  { to: "/upload/manifest", label: "Upload Manifest" },
  { to: "/upload/advice", label: "Upload Advice" },
  { to: "/shipments", label: "Shipments" },
  { to: "/advices", label: "Advices" },
  { to: "/alerts", label: "Alerts" },
];

export default function Layout() {
  return (
    <div className="min-h-screen flex">
      <aside className="w-56 shrink-0 border-r border-slate-800 bg-slate-900/80 p-4 flex flex-col">
        <div className="mb-8 px-2">
          <p className="text-lg font-bold text-white tracking-tight">A1shop</p>
          <p className="text-xs text-slate-500">Aramex Reconciliation</p>
        </div>
        <nav className="flex flex-col gap-1">
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              end={l.to === "/"}
              className={({ isActive }) =>
                `px-3 py-2 rounded-lg text-sm transition-colors ${
                  isActive
                    ? "bg-emerald-500/15 text-emerald-300 font-medium"
                    : "text-slate-400 hover:text-white hover:bg-slate-800"
                }`
              }
            >
              {l.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="flex-1 p-8 overflow-auto">
        <Outlet />
      </main>
    </div>
  );
}
