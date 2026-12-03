import { useNavigate } from "react-router-dom";
import { Compass, LogOut } from "lucide-react";
import { useAuth } from "../../feature/auth/hooks/useAuth.js";

export function AppHeader({ breadcrumb, rightSlot }) {
    const navigate = useNavigate();
    const { user, handleLogout } = useAuth();

    const onSignOut = async () => {
        await handleLogout();
        navigate("/login");
    };

    return (
        <header className="app-header">
            <div className="app-header__inner">
                <div className="app-header__left">
                    <button
                        type="button"
                        className="app-header__brand"
                        onClick={() => navigate("/")}
                    >
                        <span className="app-header__logo" aria-hidden="true">
                            <Compass size={15} strokeWidth={2.2} />
                        </span>
                        <span className="app-header__name">CareerPilot</span>
                    </button>

                    {breadcrumb && (
                        <>
                            <span className="app-header__sep">/</span>
                            <span className="app-header__crumb">{breadcrumb}</span>
                        </>
                    )}
                </div>

                <div className="app-header__right">
                    {rightSlot}
                    {user && (
                        <div className="app-header__user">
                            <span className="app-header__avatar">
                                {(user.username || user.email || "U")[0]}
                            </span>
                            <span>{user.username || user.email}</span>
                        </div>
                    )}
                    <button
                        type="button"
                        className="button ghost-button"
                        onClick={onSignOut}
                        style={{ padding: "0.45rem 0.7rem", fontSize: "0.8rem" }}
                    >
                        <LogOut size={14} />
                        <span>Sign out</span>
                    </button>
                </div>
            </div>
        </header>
    );
}
