import { Suspense, lazy } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import Protected from "./feature/auth/components/Protected.jsx";

const Login = lazy(() => import("./feature/auth/pages/Login.jsx"));
const Register = lazy(() => import("./feature/auth/pages/Register.jsx"));
const Home = lazy(() => import("./feature/interview/pages/Home.jsx"));
const Interview = lazy(() => import("./feature/interview/pages/Interview.jsx"));

function RouteFallback() {
    return (
        <div className="canvas-grid" style={{ minHeight: "100vh" }}>
            <div className="workspace-skeleton">
                <div className="skeleton-block" style={{ height: 42, width: 260 }} />
                <div className="skeleton-block" style={{ height: 380, width: "100%" }} />
            </div>
        </div>
    );
}

export function AppRoutes() {
    return (
        <BrowserRouter>
            <Suspense fallback={<RouteFallback />}>
                <Routes>
                    <Route path="/login" element={<Login />} />
                    <Route path="/register" element={<Register />} />
                    <Route
                        path="/"
                        element={
                            <Protected>
                                <Home />
                            </Protected>
                        }
                    />
                    <Route
                        path="/interview/:interviewId"
                        element={
                            <Protected>
                                <Interview />
                            </Protected>
                        }
                    />
                </Routes>
            </Suspense>
        </BrowserRouter>
    );
}
