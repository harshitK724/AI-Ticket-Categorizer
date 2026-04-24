import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { QueuePage } from "./pages/QueuePage";
import { StatsPage } from "./pages/StatsPage";
import { SubmitPage } from "./pages/SubmitPage";
import { TicketDetailPage } from "./pages/TicketDetailPage";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<QueuePage />} />
        <Route path="/new" element={<SubmitPage />} />
        <Route path="/tickets/:id" element={<TicketDetailPage />} />
        <Route path="/stats" element={<StatsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
