import { Navigate, Route, Routes } from "react-router-dom";
import DisplayBoard from "../features/queue/DisplayBoard.jsx";
import TokenStatus from "../features/queue/TokenStatus.jsx";
import Kiosk from "../features/registration/Kiosk.jsx";
import PhoneRegistration from "../features/registration/PhoneRegistration.jsx";
import Reports from "../features/reports/Reports.jsx";
import Accounts from "../features/staff/Accounts.jsx";
import Departments from "../features/staff/Departments.jsx";
import Login from "../features/staff/Login.jsx";
import StaffQueue from "../features/staff/StaffQueue.jsx";
import { useAuth } from "./auth.jsx";
import { PublicLayout, StaffLayout } from "./layouts.jsx";

function Protected({ admin = false, children }) {
  const { user, ready } = useAuth();
  if (!ready) return <p className="muted page">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (admin && user.role !== "admin") return <Navigate to="/staff" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/kiosk" element={<Kiosk />} />
      <Route path="/display" element={<DisplayBoard />} />
      <Route element={<PublicLayout />}>
        <Route path="/" element={<PhoneRegistration />} />
        <Route path="/t/:code" element={<TokenStatus />} />
        <Route path="/login" element={<Login />} />
        <Route
          path="*"
          element={
            <div className="page">
              <h1>Page not found</h1>
              <a href="/">Get a token</a>
            </div>
          }
        />
      </Route>
      <Route element={<Protected><StaffLayout /></Protected>}>
        <Route path="/staff" element={<StaffQueue />} />
        <Route path="/admin/reports" element={<Protected admin><Reports /></Protected>} />
        <Route path="/admin/departments" element={<Protected admin><Departments /></Protected>} />
        <Route path="/admin/accounts" element={<Protected admin><Accounts /></Protected>} />
      </Route>
    </Routes>
  );
}
