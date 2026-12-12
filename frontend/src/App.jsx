import React from "react";
import { Routes, Route, NavLink } from "react-router-dom";
import Dashboard from "./pages/Dashboard.jsx";
import Analyze from "./pages/Analyze.jsx";
import Result from "./pages/Result.jsx";
import History from "./pages/History.jsx";
import Research from "./pages/Research.jsx";

export default function App() {
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark">M</span>
          <div>
            <div className="brand-title">PhishX</div>
            <div className="brand-subtitle">Explainable Multimodal Phishing Detection</div>
          </div>
        </div>
        <nav className="nav">
          <NavLink to="/" end className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>Dashboard</NavLink>
          <NavLink to="/analyze" className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>Analyze</NavLink>
          <NavLink to="/history" className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>History</NavLink>
          <NavLink to="/research" className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>Research</NavLink>
        </nav>
      </header>
      <main className="content">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/analyze" element={<Analyze />} />
          <Route path="/result/:id" element={<Result />} />
          <Route path="/history" element={<History />} />
          <Route path="/research" element={<Research />} />
        </Routes>
      </main>
      <footer className="footer">
        PhishX is  research prototype. It does not guarantee Attack( Showing only Risk Rate), @2026 by Ganesh C,Krishna H,Ajay S All rights reserved.
      </footer>
    </div>
  );
}
