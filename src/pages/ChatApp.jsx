import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import Sidebar from '../components/Sidebar'
import ChatWindow from '../components/ChatWindow'
import { PanelLeftClose, Sun, Moon, Coffee, LogOut, FileText, X, Settings2 } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import SettingsModal from '../components/SettingsModal'
import API_BASE_URL from '../api_config'

function ChatApp() {
    const [messages, setMessages] = useState([])
    const [theme, setTheme] = useState('dark') // 'dark', 'light', 'warm'
    const [chats, setChats] = useState([])
    const [currentChatId, setCurrentChatId] = useState(null)
    const [language, setLanguage] = useState('English') // 'English', 'Hindi', 'Tamil'
    const [viewerDocument, setViewerDocument] = useState(null)
    const [showSettings, setShowSettings] = useState(false)
    const [aiPersona, setAiPersona] = useState('Helpful Paralegal')
    const navigate = useNavigate()

    useEffect(() => {
        const token = localStorage.getItem("token");
        if (!token) navigate('/login');
    }, [navigate]);

    const handleLogout = () => {
        localStorage.removeItem("token");
        localStorage.removeItem("user");
        navigate('/login');
    };

    // Fetch Sidebar Chats on Mount
    const fetchChats = async () => {
        try {
            const token = localStorage.getItem("token");
            if (!token) return;
            const res = await fetch(`${API_BASE_URL}/chats`, {
                headers: { "Authorization": `Bearer ${token}` }
            })
            if (res.status === 401) {
                handleLogout();
                return;
            }
            const data = await res.json()
            setChats(data)
        } catch (e) { console.error("Could not fetch chats.") }
    }

    useEffect(() => {
        fetchChats()
    }, [])

    // Load Messages when you click a chat
    useEffect(() => {
        if (currentChatId) {
            const token = localStorage.getItem("token");
            fetch(`${API_BASE_URL}/chats/${currentChatId}/messages`, {
                headers: { "Authorization": `Bearer ${token}` }
            })
                .then(res => {
                    if (res.status === 401) handleLogout();
                    return res.json()
                })
                .then(data => setMessages(data))
                .catch(e => console.error(e))
        } else {
            setMessages([])
        }
    }, [currentChatId])

    useEffect(() => {
        // Safely update the HTML Document element level so variables propagate down correctly
        document.documentElement.className = ''
        document.documentElement.classList.add(`${theme}-theme`)
    }, [theme])

    const toggleTheme = () => {
        setTheme(current => {
            if (current === 'dark') return 'light'
            if (current === 'light') return 'warm'
            return 'dark'
        })
    }

    const toggleLanguage = () => {
        setLanguage(current => {
            if (current === 'English') return 'Hindi'
            if (current === 'Hindi') return 'Tamil'
            return 'English'
        })
    }

    const getThemeIcon = () => {
        if (theme === 'dark') return <Moon size={16} />
        if (theme === 'light') return <Sun size={16} />
        return <Coffee size={16} />
    }

    return (
        <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.4 }}
            className="flex h-screen bg-theme-main text-theme-primary overflow-hidden font-sans transition-colors duration-300"
        >
            <Sidebar
                chats={chats}
                currentChatId={currentChatId}
                setCurrentChatId={setCurrentChatId}
                setMessages={setMessages}
                refreshChats={fetchChats}
            />
            <div className="flex-1 flex flex-col h-full bg-theme-main relative transition-colors duration-300">
                <header className="h-14 flex items-center justify-between px-4 bg-theme-main shrink-0 text-theme-muted border-b border-theme-border/30">
                    <div className="flex items-center gap-3">
                        <button className="hover:text-theme-primary transition-colors">
                            <PanelLeftClose size={20} />
                        </button>
                        <button className="text-[15px] font-semibold flex items-center gap-2 hover:bg-theme-hover text-theme-primary px-3 py-1.5 rounded-lg transition-colors">
                            ⚖️ LexAssist <span className="text-xs text-theme-muted mt-0.5">⌄</span>
                        </button>
                    </div>
                    <div className="flex items-center gap-3">
                        <button
                            onClick={() => setShowSettings(true)}
                            className="flex items-center gap-2 text-xs font-semibold px-2.5 py-1.5 rounded-lg bg-theme-hover text-theme-primary transition-colors hover:opacity-80 border border-theme-border/50"
                            title="Chat Settings"
                        >
                            <Settings2 size={16} />
                        </button>
                        <button
                            onClick={toggleTheme}
                            className="flex items-center gap-2 text-xs font-semibold px-2.5 py-1.5 rounded-lg bg-theme-hover text-theme-primary transition-colors hover:opacity-80 border border-theme-border/50"
                            title="Toggle Theme"
                        >
                            {getThemeIcon()}
                            <span className="capitalize">{theme}</span>
                        </button>
                        <button
                            onClick={toggleLanguage}
                            className="text-xs font-semibold px-2.5 py-1.5 rounded-lg bg-theme-hover text-theme-primary transition-colors hover:opacity-80 border border-theme-border/50 flex items-center gap-1.5"
                        >
                            <span className="text-[13px] font-medium font-serif mr-0.5 opacity-80">A/अ</span> {language}
                        </button>
                        <button
                            onClick={handleLogout}
                            className="flex items-center gap-2 text-xs font-semibold px-2.5 py-1.5 ml-1 rounded-lg bg-red-500/10 text-red-500 transition-colors hover:opacity-80 border border-red-500/20"
                            title="Log Out"
                        >
                            <LogOut size={16} />
                        </button>
                    </div>
                </header>

                <div className="flex-1 overflow-hidden relative flex">
                    <main className="flex-1 overflow-hidden relative">
                        <ChatWindow
                            messages={messages}
                            setMessages={setMessages}
                            currentChatId={currentChatId}
                            setCurrentChatId={setCurrentChatId}
                            refreshChats={fetchChats}
                            language={language}
                            onDocumentUpload={setViewerDocument}
                            aiPersona={aiPersona}
                        />
                    </main>
                    {viewerDocument && (
                        <motion.aside
                            initial={{ width: 0, opacity: 0, scale: 0.95 }}
                            animate={{ width: '45%', opacity: 1, scale: 1 }}
                            exit={{ width: 0, opacity: 0, scale: 0.95 }}
                            transition={{ duration: 0.4, type: "spring", stiffness: 200, damping: 25 }}
                            className="h-full border-l border-theme-border/30 bg-theme-sidebar flex flex-col shrink-0 shadow-xl z-20"
                        >
                            <div className="h-10 border-b border-theme-border/30 flex items-center justify-between px-3 text-theme-primary bg-theme-main/50 shrink-0">
                                <span className="font-medium text-[13px] truncate flex items-center gap-2">
                                    <FileText size={14} className="text-blue-400" />
                                    {viewerDocument.name}
                                </span>
                                <button onClick={() => setViewerDocument(null)} className="hover:bg-theme-hover text-theme-muted hover:text-red-400 p-1.5 rounded-md transition-colors" title="Close Viewer">
                                    <X size={16} />
                                </button>
                            </div>
                            <div className="flex-1 overflow-hidden flex items-center justify-center p-2 bg-[#1e1e1e]/50 relative backdrop-blur-sm">
                                {viewerDocument.type === 'image' ? (
                                    <img src={viewerDocument.url} alt="Document" className="max-w-full max-h-full object-contain shadow-[0_0_15px_rgba(0,0,0,0.5)] rounded-md border border-theme-border/30 bg-[#000]" />
                                ) : (
                                    <object data={viewerDocument.url} type="application/pdf" className="w-full h-full rounded-md shadow-[0_0_15px_rgba(0,0,0,0.5)] border border-theme-border/30 bg-white" />
                                )}
                            </div>
                        </motion.aside>
                    )}
                </div>
            </div>

            <SettingsModal
                isOpen={showSettings}
                onClose={() => setShowSettings(false)}
                aiPersona={aiPersona}
                setAiPersona={setAiPersona}
            />
        </motion.div>
    )
}

export default ChatApp
