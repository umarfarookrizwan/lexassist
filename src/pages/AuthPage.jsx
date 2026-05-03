import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import API_BASE_URL from '../api_config';


export default function AuthPage() {
    const [isLogin, setIsLogin] = useState(true);
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [fullName, setFullName] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            if (isLogin) {
                const formData = new URLSearchParams();
                formData.append('username', username);
                formData.append('password', password);

                const res = await fetch(`${API_BASE_URL}/login`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/x-www-form-urlencoded",
                    },
                    body: formData.toString()
                });

                const data = await res.json();
                if (!res.ok) {
                    throw new Error(data.detail || "Login failed");
                }

                localStorage.setItem("token", data.access_token);
                localStorage.setItem("user", JSON.stringify(data.user));
                navigate('/chat');
            } else {
                const res = await fetch(`${API_BASE_URL}/signup`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        username,
                        password,
                        full_name: fullName
                    })
                });

                const data = await res.json();
                if (!res.ok) {
                    throw new Error(data.detail || "Signup failed");
                }

                // Auto login
                const formLogin = new URLSearchParams();
                formLogin.append('username', username);
                formLogin.append('password', password);
                const loginRes = await fetch(`${API_BASE_URL}/login`, {
                    method: "POST",
                    headers: { "Content-Type": "application/x-www-form-urlencoded" },
                    body: formLogin.toString()
                });
                const loginData = await loginRes.json();
                localStorage.setItem("token", loginData.access_token);
                localStorage.setItem("user", JSON.stringify(loginData.user));
                navigate('/chat');
            }
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.98 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.98 }}
            transition={{ duration: 0.4 }}
            className="min-h-screen bg-[#000000] text-gray-200 font-sans flex items-center justify-center p-6"
        >
            <motion.div
                layout
                className="w-full max-w-md bg-[#111] p-8 rounded-2xl border border-white/10 shadow-2xl overflow-hidden relative"
            >
                <div className="text-center mb-8">
                    <span className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-gray-500">
                        ⚖️ LexAssist
                    </span>
                    <p className="text-gray-400 mt-2 text-sm">
                        {isLogin ? "Welcome back. Log in to continue." : "Create an account to get started."}
                    </p>
                </div>

                {error && (
                    <div className="mb-6 p-3 bg-red-500/10 border border-red-500/50 rounded-lg text-red-400 text-sm text-center">
                        {error}
                    </div>
                )}

                <form onSubmit={handleSubmit} className="space-y-5 relative">
                    <AnimatePresence mode="popLayout">
                        {!isLogin && (
                            <motion.div
                                initial={{ opacity: 0, y: -20, height: 0 }}
                                animate={{ opacity: 1, y: 0, height: 'auto' }}
                                exit={{ opacity: 0, y: -20, height: 0 }}
                                transition={{ duration: 0.3 }}
                                className="overflow-hidden"
                            >
                                <label className="block text-sm font-medium text-gray-400 mb-1">Full Name</label>
                                <input
                                    type="text"
                                    required
                                    value={fullName}
                                    onChange={(e) => setFullName(e.target.value)}
                                    className="w-full bg-[#1a1a1a] border border-white/10 rounded-lg px-4 py-3 text-white placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-purple-500/50 transition-all"
                                    placeholder="John Doe"
                                />
                            </motion.div>
                        )}
                    </AnimatePresence>

                    <motion.div layout>
                        <label className="block text-sm font-medium text-gray-400 mb-1">Username</label>
                        <input
                            type="text"
                            required
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                            className="w-full bg-[#1a1a1a] border border-white/10 rounded-lg px-4 py-3 text-white placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-purple-500/50 transition-all"
                            placeholder="advocate_john"
                        />
                    </motion.div>

                    <motion.div layout>
                        <label className="block text-sm font-medium text-gray-400 mb-1">Password</label>
                        <input
                            type="password"
                            required
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            className="w-full bg-[#1a1a1a] border border-white/10 rounded-lg px-4 py-3 text-white placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-purple-500/50 transition-all"
                            placeholder="••••••••"
                        />
                    </motion.div>

                    <motion.button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-white text-black font-semibold rounded-lg px-4 py-3 mt-4 hover:bg-gray-200 transition-colors disabled:opacity-50"
                    >
                        {loading ? "Please wait..." : (isLogin ? "Sign In" : "Create Account")}
                    </motion.button>
                </form>

                <div className="mt-8 text-center text-sm text-gray-500">
                    {isLogin ? "Don't have an account?" : "Already have an account?"}{" "}
                    <button
                        onClick={() => { setIsLogin(!isLogin); setError(''); }}
                        className="text-white hover:underline transition-all font-medium ml-1"
                    >
                        {isLogin ? "Sign up" : "Log in"}
                    </button>
                </div>
            </motion.div>
        </motion.div>
    );
}
