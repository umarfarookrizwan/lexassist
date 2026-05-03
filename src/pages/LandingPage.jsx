import { Link } from 'react-router-dom';
import { ArrowUpRight, FileText, Globe, Search, Shield, Zap } from 'lucide-react';
import { motion } from 'framer-motion';

export default function LandingPage() {
    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.5 }}
            className="min-h-screen bg-[#000000] text-gray-200 font-sans overflow-x-hidden selection:bg-white/20"
        >
            {/* Navbar */}
            <motion.nav
                initial={{ y: -50, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ duration: 0.6, ease: "easeOut" }}
                className="fixed top-0 left-0 w-full flex items-center justify-between px-6 py-4 z-50 bg-black/40 backdrop-blur-md border-b border-white/5"
            >
                <div className="flex items-center gap-2 text-white font-semibold text-lg hover:text-gray-300 transition-colors cursor-pointer">
                    <motion.span
                        whileHover={{ rotate: 15, scale: 1.1 }}
                        className="text-xl inline-block"
                    >⚖️</motion.span>
                    LexAssist
                </div>
                <div className="hidden md:flex items-center gap-8 text-sm font-medium">
                    <a href="#features" className="text-gray-400 hover:text-white transition-colors">Features</a>
                    <a href="#how-it-works" className="text-gray-400 hover:text-white transition-colors">How it works</a>
                    <a href="#about" className="text-gray-400 hover:text-white transition-colors">About</a>
                </div>
                <div>
                    <Link to="/chat">
                        <motion.div
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                            className="flex items-center gap-2 bg-white text-black px-4 py-2 rounded-full text-sm font-semibold hover:bg-gray-200 transition-colors"
                        >
                            Try LexAssist
                            <ArrowUpRight size={16} />
                        </motion.div>
                    </Link>
                </div>
            </motion.nav>

            {/* Hero Section */}
            <section className="relative pt-40 pb-24 px-6 md:px-12 max-w-7xl mx-auto flex flex-col items-center text-center">
                {/* Subtle background glow */}
                <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-gradient-to-r from-blue-900/20 to-purple-900/20 rounded-full blur-[100px] -z-10 pointer-events-none"></div>

                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, delay: 0.2 }}
                    className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-white/10 bg-white/5 backdrop-blur-sm mb-8 animate-fade-in"
                >
                    <span className="text-xs font-semibold text-purple-400">New Release</span>
                    <span className="text-xs text-gray-300">LexAssist 1.0 is now live</span>
                </motion.div>

                <motion.h1
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.6, delay: 0.3 }}
                    className="text-5xl md:text-7xl lg:text-8xl font-bold tracking-tight text-transparent bg-clip-text bg-gradient-to-br from-white via-white to-gray-500 mb-8 leading-tight"
                >
                    Your AI Legal <br className="hidden md:block" /> Companion.
                </motion.h1>

                <motion.p
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.6, delay: 0.4 }}
                    className="text-lg md:text-xl text-gray-400 max-w-2xl mb-12 font-light leading-relaxed"
                >
                    We’ve trained a specialized model to interact in a conversational way, specifically tailored for the Indian Legal Context. Upload case files, analyze documents, and get deeply-researched, context-aware answers.
                </motion.p>

                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.6, delay: 0.5 }}
                    className="flex flex-col sm:flex-row items-center gap-4"
                >
                    <Link to="/chat">
                        <motion.div
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                            className="flex items-center gap-2 bg-white text-black px-8 py-3.5 rounded-full text-base font-semibold hover:bg-gray-200 transition-colors cursor-pointer"
                        >
                            Start Chatting <ArrowUpRight size={18} />
                        </motion.div>
                    </Link>
                    <a href="#features">
                        <motion.div
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                            className="flex items-center gap-2 bg-transparent border border-white/20 text-white px-8 py-3.5 rounded-full text-base font-semibold hover:bg-white/10 transition-colors cursor-pointer"
                        >
                            Explore Features
                        </motion.div>
                    </a>
                </motion.div>
            </section>

            {/* Product Image / Demo Video Placeholder */}
            <motion.section
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.8, delay: 0.6 }}
                className="px-6 md:px-12 max-w-6xl mx-auto mb-32"
            >
                <div className="relative rounded-2xl md:rounded-[32px] overflow-hidden border border-white/10 bg-[#0a0a0a] shadow-2xl shadow-purple-900/10 group aspect-[16/9] flex items-center justify-center">
                    <div className="absolute inset-0 bg-gradient-to-b from-transparent to-black/50 z-10 pointer-events-none"></div>
                    {/* A Mock UI representation */}
                    <div className="w-full h-full p-2 md:p-6 opacity-80 group-hover:opacity-100 transition-opacity duration-700">
                        <div className="w-full h-full border border-white/5 rounded-xl md:rounded-2xl bg-[#111] overflow-hidden flex flex-col shadow-inner">
                            {/* Mock Header */}
                            <div className="h-10 border-b border-white/5 flex items-center px-4 gap-2">
                                <div className="w-3 h-3 rounded-full bg-red-500/80"></div>
                                <div className="w-3 h-3 rounded-full bg-yellow-500/80"></div>
                                <div className="w-3 h-3 rounded-full bg-green-500/80"></div>
                            </div>
                            {/* Mock Content */}
                            <div className="flex-1 p-6 flex flex-col gap-6">
                                <motion.div
                                    initial={{ x: -20, opacity: 0 }}
                                    whileInView={{ x: 0, opacity: 1 }}
                                    viewport={{ once: true }}
                                    transition={{ duration: 0.5 }}
                                    className="w-3/4 self-start bg-[#1a1a1a] rounded-2xl p-4 border border-white/5 text-sm text-gray-400 font-mono"
                                >
                                    <span className="text-gray-300">User:</span> Explain the doctrine of basic structure in Kesavananda Bharati case?
                                </motion.div>
                                <motion.div
                                    initial={{ x: 20, opacity: 0 }}
                                    whileInView={{ x: 0, opacity: 1 }}
                                    viewport={{ once: true }}
                                    transition={{ duration: 0.5, delay: 0.3 }}
                                    className="w-5/6 self-start flex gap-3 mt-4"
                                >
                                    <div className="w-8 h-8 rounded-full bg-purple-600 flex items-center justify-center text-white text-xs font-bold shrink-0">AI</div>
                                    <div className="bg-[#222] rounded-2xl p-5 border border-white/5 text-sm text-gray-300 leading-relaxed shadow-lg flex-1 font-sans">
                                        <span className="font-semibold text-white">The Doctrine of Basic Structure</span> was established by the Supreme Court of India in the landmark judgement of Kesavananda Bharati v. State of Kerala (1973). It holds that Parliament's power to amend the Constitution is not absolute...
                                        <div className="mt-4 flex gap-2">
                                            <span className="px-2 py-1 rounded bg-white/5 border border-white/10 text-xs text-purple-300 font-mono hover:bg-white/10 transition-colors cursor-pointer">Kesavananda_Bharati.pdf (Pg. 45)</span>
                                        </div>
                                    </div>
                                </motion.div>
                            </div>
                        </div>
                    </div>
                </div>
            </motion.section>

            {/* Features Section */}
            <section id="features" className="py-24 px-6 md:px-12 bg-zinc-950 border-t border-white/5">
                <div className="max-w-7xl mx-auto">
                    <div className="mb-16">
                        <h2 className="text-3xl md:text-5xl font-bold tracking-tight text-white mb-6">Designed for modern legal professionals.</h2>
                        <p className="text-xl text-gray-400 max-w-2xl">
                            We've built a suite of powerful tools to help you navigate legal complexities faster and with unprecedented accuracy.
                        </p>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {/* Feature 1 */}
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true, margin: "-100px" }}
                            transition={{ duration: 0.5, delay: 0.1 }}
                            whileHover={{ y: -5 }}
                            className="bg-[#0f0f0f] border border-white/5 p-8 rounded-2xl hover:bg-[#151515] transition-colors duration-300"
                        >
                            <div className="w-12 h-12 bg-blue-500/10 rounded-xl flex items-center justify-center text-blue-400 mb-6">
                                <Search size={24} />
                            </div>
                            <h3 className="text-xl font-semibold text-white mb-3">Hybrid RAG Engine</h3>
                            <p className="text-gray-400 leading-relaxed">
                                Combines semantic FAISS vectors with exact keyword matching (BM25) to ensure nothing is missed in massive case files.
                            </p>
                        </motion.div>

                        {/* Feature 2 */}
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true, margin: "-100px" }}
                            transition={{ duration: 0.5, delay: 0.2 }}
                            whileHover={{ y: -5 }}
                            className="bg-[#0f0f0f] border border-white/5 p-8 rounded-2xl hover:bg-[#151515] transition-colors duration-300"
                        >
                            <div className="w-12 h-12 bg-purple-500/10 rounded-xl flex items-center justify-center text-purple-400 mb-6">
                                <FileText size={24} />
                            </div>
                            <h3 className="text-xl font-semibold text-white mb-3">Multi-modal Ingestion</h3>
                            <p className="text-gray-400 leading-relaxed">
                                Upload PDFs or images of documents. Our built-in OCR effortlessly extracts and indexes text on the fly.
                            </p>
                        </motion.div>

                        {/* Feature 3 */}
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true, margin: "-100px" }}
                            transition={{ duration: 0.5, delay: 0.3 }}
                            whileHover={{ y: -5 }}
                            className="bg-[#0f0f0f] border border-white/5 p-8 rounded-2xl hover:bg-[#151515] transition-colors duration-300"
                        >
                            <div className="w-12 h-12 bg-green-500/10 rounded-xl flex items-center justify-center text-green-400 mb-6">
                                <Globe size={24} />
                            </div>
                            <h3 className="text-xl font-semibold text-white mb-3">Multilingual Capabilities</h3>
                            <p className="text-gray-400 leading-relaxed">
                                Translate queries and responses seamlessly. Supporting native interaction in English, Hindi, and Tamil.
                            </p>
                        </motion.div>

                        {/* Feature 4 */}
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true, margin: "-100px" }}
                            transition={{ duration: 0.5, delay: 0.4 }}
                            whileHover={{ y: -5 }}
                            className="bg-[#0f0f0f] border border-white/5 p-8 rounded-2xl hover:bg-[#151515] transition-colors duration-300"
                        >
                            <div className="w-12 h-12 bg-yellow-500/10 rounded-xl flex items-center justify-center text-yellow-400 mb-6">
                                <Zap size={24} />
                            </div>
                            <h3 className="text-xl font-semibold text-white mb-3">Instant Visual Citations</h3>
                            <p className="text-gray-400 leading-relaxed">
                                Every generated response points back to the exact passage. Eliminate AI hallucinations entirely.
                            </p>
                        </motion.div>

                        {/* Feature 5 */}
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true, margin: "-100px" }}
                            transition={{ duration: 0.5, delay: 0.5 }}
                            whileHover={{ y: -5 }}
                            className="bg-[#0f0f0f] border border-white/5 p-8 rounded-2xl hover:bg-[#151515] transition-colors duration-300 md:col-span-2 lg:col-span-2"
                        >
                            <div className="flex h-full flex-col justify-between">
                                <div>
                                    <div className="w-12 h-12 bg-red-500/10 rounded-xl flex items-center justify-center text-red-400 mb-6">
                                        <Shield size={24} />
                                    </div>
                                    <h3 className="text-xl font-semibold text-white mb-3">Private & Secure by Design</h3>
                                    <p className="text-gray-400 leading-relaxed max-w-xl">
                                        Your legal documents are sensitive. LexAssist operates with local vector databases and strict conversation isolation, ensuring client confidentiality is never compromised.
                                    </p>
                                </div>
                                <div className="mt-8">
                                    <Link to="/chat" className="text-sm font-semibold text-white hover:text-gray-300 flex items-center gap-1 group">
                                        Experience secure analysis
                                        <motion.div whileHover={{ x: 3, y: -3 }}>
                                            <ArrowUpRight size={14} className="ml-1" />
                                        </motion.div>
                                    </Link>
                                </div>
                            </div>
                        </motion.div>

                    </div>
                </div>
            </section>

            {/* Footer */}
            <footer className="border-t border-white/10 py-12 px-6 bg-black">
                <div className="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-center gap-6">
                    <div className="flex items-center gap-2 text-white font-semibold">
                        <span className="text-xl">⚖️</span> LexAssist
                    </div>
                    <div className="text-sm text-gray-500">
                        &copy; {new Date().getFullYear()} LexAssist Inc. All rights reserved.
                    </div>
                </div>
            </footer>
        </motion.div>
    );
}
