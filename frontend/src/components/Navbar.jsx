import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext.jsx";

const linkClass = ({ isActive }) =>
  `rounded-xl px-3 py-2 text-sm font-semibold transition ${
    isActive ? "bg-indigo-50 text-indigo-700" : "text-slate-600 hover:bg-slate-100"
  }`;

export function Navbar() {
  const { user, isAdmin, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const navigate = useNavigate();

  function signOut() {
    logout();
    setMenuOpen(false);
    navigate("/login", { replace: true });
  }

  const links = (
    <>
      <NavLink className={linkClass} onClick={() => setMenuOpen(false)} to="/">Events</NavLink>
      <NavLink className={linkClass} onClick={() => setMenuOpen(false)} to="/bookings">My Bookings</NavLink>
      {isAdmin && <NavLink className={linkClass} onClick={() => setMenuOpen(false)} to="/admin">Admin</NavLink>}
    </>
  );

  return (
    <header className="sticky top-0 z-30 border-b border-white/60 bg-white/85 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <Link className="flex items-center gap-2.5" to="/">
          <span className="grid size-10 place-items-center rounded-2xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-md shadow-indigo-200">
            <svg aria-hidden="true" className="size-5" fill="none" viewBox="0 0 24 24">
              <path d="M4 8.5A2.5 2.5 0 0 0 6.5 6h11A2.5 2.5 0 0 0 20 8.5v1a2.5 2.5 0 0 0 0 5v1a2.5 2.5 0 0 0-2.5 2.5h-11A2.5 2.5 0 0 0 4 15.5v-1a2.5 2.5 0 0 0 0-5v-1Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="1.7" />
              <path d="M12 8v1m0 2v1m0 2v1" stroke="currentColor" strokeLinecap="round" strokeWidth="1.7" />
            </svg>
          </span>
          <span className="text-lg font-extrabold tracking-tight text-slate-900">Tixly<span className="text-indigo-600">.</span></span>
        </Link>

        <nav aria-label="Main navigation" className="hidden items-center gap-1 md:flex">{links}</nav>
        <div className="hidden items-center gap-4 md:flex">
          <span className="text-sm font-medium text-slate-600">{user?.name}</span>
          <button className="text-sm font-semibold text-slate-500 transition hover:text-rose-700" onClick={signOut} type="button">
            Log out
          </button>
        </div>
        <button
          aria-expanded={menuOpen}
          aria-label="Toggle navigation"
          className="grid size-10 place-items-center rounded-xl border border-slate-200 text-slate-700 md:hidden"
          onClick={() => setMenuOpen((open) => !open)}
          type="button"
        >
          <span aria-hidden="true">{menuOpen ? "×" : "☰"}</span>
        </button>
      </div>
      {menuOpen && (
        <div className="border-t border-slate-100 bg-white px-4 py-4 md:hidden">
          <nav aria-label="Mobile navigation" className="flex flex-col gap-1">{links}</nav>
          <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-4">
            <span className="text-sm font-medium text-slate-600">{user?.name}</span>
            <button className="text-sm font-semibold text-rose-700" onClick={signOut} type="button">Log out</button>
          </div>
        </div>
      )}
    </header>
  );
}
