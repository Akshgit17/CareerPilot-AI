import { useContext, useState } from "react";
import { AuthContext } from "../auth.context.js";
import { login, logout, register } from "../services/auth.api.js";

export const useAuth = () => {
    const context = useContext(AuthContext);
    const { user, setUser, loading, setLoading } = context;
    const [authError, setAuthError] = useState(null);
    const [submitting, setSubmitting] = useState(false);

    const handleLogin = async ({ email, password }) => {
        setSubmitting(true);
        setAuthError(null);
        try {
            const data = await login({ email, password });
            if (!data?.user) {
                setAuthError("Unable to sign in. Please try again.");
                return false;
            }
            setUser(data.user);
            return true;
        } catch (err) {
            const msg = err?.response?.data?.message || "Invalid email or password.";
            setAuthError(msg);
            return false;
        } finally {
            setSubmitting(false);
        }
    };

    const handleRegister = async ({ username, email, password }) => {
        setSubmitting(true);
        setAuthError(null);
        try {
            const data = await register({ username, email, password });
            if (!data?.user) {
                setAuthError("Unable to create account. Please try again.");
                return false;
            }
            setUser(data.user);
            return true;
        } catch (err) {
            const msg =
                err?.response?.data?.errors?.[0]?.msg ||
                err?.response?.data?.message ||
                "Registration failed. Check your details.";
            setAuthError(msg);
            return false;
        } finally {
            setSubmitting(false);
        }
    };

    const handleLogout = async () => {
        setLoading(true);
        try {
            await logout();
            setUser(null);
        } catch (err) {
            console.error("[useAuth] logout error:", err);
            setUser(null);
        } finally {
            setLoading(false);
        }
    };

    return {
        user,
        loading,
        submitting,
        authError,
        setAuthError,
        handleLogin,
        handleLogout,
        handleRegister,
    };
};
