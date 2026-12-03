import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { motion } from "motion/react";
import { Eye, EyeOff, Loader2, Lock, Mail, User } from "lucide-react";
import "../auth.form.css";
import { useAuth } from "../hooks/useAuth.js";
import { AuthShowcase } from "../components/AuthShowcase.jsx";
import { SpotlightCard } from "../../../components/ui/SpotlightCard.jsx";

const Register = () => {
    const navigate = useNavigate();
    const [username, setUsername] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [showPassword, setShowPassword] = useState(false);

    const { submitting, authError, setAuthError, handleRegister } = useAuth();

    const handleSubmit = async (e) => {
        e.preventDefault();
        const success = await handleRegister({ username, email, password });
        if (success) {
            navigate("/");
        }
    };

    return (
        <main className="auth-shell">
            <AuthShowcase />

            <section className="auth-shell__panel">
                <motion.div
                    style={{ width: "100%", maxWidth: "400px" }}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.28, ease: [0.16, 1, 0.3, 1] }}
                >
                    <SpotlightCard className="auth-shell__card">
                        <div className="auth-shell__header">
                            <h1>Create your account</h1>
                            <p>Save your interview plans, practice answers, and tailored resumes.</p>
                        </div>

                        {authError && (
                            <div className="auth-shell__error" role="alert">
                                {authError}
                            </div>
                        )}

                        <form className="auth-shell__form" onSubmit={handleSubmit}>
                            <div className="auth-shell__field">
                                <label htmlFor="username">Full name</label>
                                <div className="auth-shell__input-wrap">
                                    <User size={15} />
                                    <input
                                        id="username"
                                        name="username"
                                        type="text"
                                        required
                                        minLength={2}
                                        autoComplete="name"
                                        value={username}
                                        onChange={(e) => {
                                            setUsername(e.target.value);
                                            if (authError) setAuthError(null);
                                        }}
                                        placeholder="Enter your full name"
                                    />
                                </div>
                            </div>

                            <div className="auth-shell__field">
                                <label htmlFor="email">Email</label>
                                <div className="auth-shell__input-wrap">
                                    <Mail size={15} />
                                    <input
                                        id="email"
                                        name="email"
                                        type="email"
                                        required
                                        autoComplete="email"
                                        value={email}
                                        onChange={(e) => {
                                            setEmail(e.target.value);
                                            if (authError) setAuthError(null);
                                        }}
                                        placeholder="you@domain.com"
                                    />
                                </div>
                            </div>

                            <div className="auth-shell__field">
                                <label htmlFor="password">Password</label>
                                <div className="auth-shell__input-wrap">
                                    <Lock size={15} />
                                    <input
                                        id="password"
                                        name="password"
                                        type={showPassword ? "text" : "password"}
                                        required
                                        minLength={6}
                                        autoComplete="new-password"
                                        value={password}
                                        onChange={(e) => {
                                            setPassword(e.target.value);
                                            if (authError) setAuthError(null);
                                        }}
                                        placeholder="At least 6 characters"
                                    />
                                    <button
                                        type="button"
                                        className="auth-shell__toggle-pw"
                                        onClick={() => setShowPassword((v) => !v)}
                                        aria-label={showPassword ? "Hide password" : "Show password"}
                                    >
                                        {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                                    </button>
                                </div>
                            </div>

                            <button
                                type="submit"
                                className="button primary-button"
                                disabled={submitting}
                                style={{ width: "100%", height: "40px", marginTop: "0.25rem" }}
                            >
                                {submitting ? (
                                    <>
                                        <Loader2 size={15} className="spin-icon" />
                                        <span>Creating account...</span>
                                    </>
                                ) : (
                                    "Create account"
                                )}
                            </button>
                        </form>

                        <p className="auth-shell__footer">
                            Already have an account? <Link to="/login">Sign in</Link>
                        </p>
                    </SpotlightCard>
                </motion.div>
            </section>
        </main>
    );
};

export default Register;
