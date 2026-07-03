import { BrowserRouter, Route, Routes } from "react-router-dom";
import Layout from "./Layout";
import Dashboard from "./pages/Dashboard";
import UploadManifest from "./pages/UploadManifest";
import UploadAdvice from "./pages/UploadAdvice";
import Shipments from "./pages/Shipments";
import Advices from "./pages/Advices";
import AdviceDetail from "./pages/AdviceDetail";
import Alerts from "./pages/Alerts";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="upload/manifest" element={<UploadManifest />} />
          <Route path="upload/advice" element={<UploadAdvice />} />
          <Route path="shipments" element={<Shipments />} />
          <Route path="advices" element={<Advices />} />
          <Route path="advices/:id" element={<AdviceDetail />} />
          <Route path="alerts" element={<Alerts />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
