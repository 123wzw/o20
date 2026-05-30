import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import MonitorDashboard from "@/pages/MonitorDashboard";

export default function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<MonitorDashboard />} />
      </Routes>
    </Router>
  );
}
