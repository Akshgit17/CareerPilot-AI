import { useAuth } from "../hooks/useAuth.js";
import { Navigate } from "react-router-dom";

const Protected = ({ children }) => {
    const { user, loading } = useAuth();

    if (loading) {
        return (
            <div className="canvas-grid" style={{ minHeight: "100vh" }}>
                <div className="workspace-skeleton">
                    <div className="skeleton-block" style={{ height: 48, width: 280 }} />
                    <div className="skeleton-block" style={{ height: 420, width: "100%" }} />
                </div>
            </div>
        );
    }

    if (!user) {
        return <Navigate to="/login" />;
    }

    return children;
};

export default Protected;
