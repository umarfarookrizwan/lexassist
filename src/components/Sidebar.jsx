import { Edit, Search, Image as ImageIcon, Scale, BookOpen, Briefcase, User, Trash2, Pencil, Check, X, Database, ArrowLeftRight } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import API_BASE_URL from '../api_config'

export default function Sidebar({ chats, currentChatId, setCurrentChatId, setMessages, refreshChats }) {
    const navigate = useNavigate()
    const [editingChatId, setEditingChatId] = useState(null)
    const [tempTitle, setTempTitle] = useState('')
    const editInputRef = useRef(null)

    useEffect(() => {
        if (editingChatId && editInputRef.current) {
            editInputRef.current.focus()
            editInputRef.current.setSelectionRange(tempTitle.length, tempTitle.length)
        }
    }, [editingChatId])

    const handleNewChat = () => {
        setCurrentChatId(null)
        setMessages([])
    }

    const handleDeleteChat = async (e, id) => {
        e.stopPropagation()
        try {
            const token = localStorage.getItem("token") || "";
            await fetch(`${API_BASE_URL}/chats/${id}`, {
                method: 'DELETE',
                headers: { "Authorization": `Bearer ${token}` }
            })
            if (currentChatId === id) {
                setCurrentChatId(null)
                setMessages([])
            }
            refreshChats()
        } catch (e) {
            console.error("Failed to delete chat")
        }
    }

    const handleStartRename = (e, chat) => {
        e.stopPropagation()
        setEditingChatId(chat.id)
        setTempTitle(chat.title)
    }

    const handleCommitRename = async (e, id) => {
        if (e) e.stopPropagation()
        if (!tempTitle.trim() || !editingChatId) {
            setEditingChatId(null)
            return
        }

        try {
            const token = localStorage.getItem("token") || ""
            await fetch(`${API_BASE_URL}/chats/${id}`, {
                method: 'PUT',
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({ title: tempTitle.trim() })
            })
            setEditingChatId(null)
            refreshChats()
        } catch (e) {
            console.error("Failed to rename chat")
            setEditingChatId(null)
        }
    }

    const handleKeyDownRename = (e, id) => {
        if (e.key === 'Enter') {
            handleCommitRename(e, id)
        } else if (e.key === 'Escape') {
            setEditingChatId(null)
        }
    }

    return (
        <aside className="w-[260px] bg-theme-sidebar flex flex-col h-full shrink-0 text-theme-primary text-[14px] border-r border-theme-border/50 transition-colors duration-300">
            {/* Top action */}
            <div className="p-3">
                <motion.button
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={handleNewChat}
                    className="w-full hover:bg-theme-hover p-2 rounded-lg flex items-center justify-between transition-colors"
                >
                    <div className="flex items-center gap-2 font-medium">
                        <div className="w-7 h-7 rounded-full bg-theme-btn text-theme-inverted flex items-center justify-center shrink-0 border border-theme-border flex-shrink-0">
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <path fillRule="evenodd" clipRule="evenodd" d="M12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2ZM11.9961 5.07446C13.9168 5.07446 15.656 5.85695 16.9202 7.11477L15.4952 8.52554C14.5959 7.6322 13.3601 7.07446 11.9961 7.07446C9.28424 7.07446 7.08581 9.2729 7.08581 11.9847C7.08581 14.6966 9.28424 16.895 11.9961 16.895C14.183 16.895 16.0366 15.4678 16.6857 13.4847H11.9961V11.4847H18.8252C18.8785 11.8549 18.9056 12.2359 18.9056 12.6253C18.9056 16.4428 15.8136 19.5348 11.9961 19.5348C7.83063 19.5348 4.45331 16.1574 4.45331 11.9919C4.45331 7.82637 7.83063 4.44905 11.9961 4.44905Z" fill="currentColor" />
                            </svg>
                        </div>
                        <span>New chat</span>
                    </div>
                    <Edit size={16} className="text-theme-primary" />
                </motion.button>
            </div>

            <div className="flex-1 overflow-y-auto custom-scrollbar px-3 space-y-5 pb-4">
                {/* Core Nav */}
                <div className="space-y-0.5">
                    <button className="w-full flex items-center gap-3 px-2 py-2.5 rounded-lg hover:bg-theme-hover text-theme-primary transition-colors">
                        <Search size={18} className="text-theme-primary" />
                        <span>Search Records</span>
                    </button>
                    <button 
                        onClick={() => navigate('/encyclopedia')}
                        className="w-full flex items-center gap-3 px-2 py-2.5 rounded-lg hover:bg-theme-hover text-theme-primary transition-colors"
                    >
                        <BookOpen size={18} className="text-emerald-500" />
                        <span>Legal Encyclopedia</span>
                    </button>
                    <button 
                        onClick={() => navigate('/compare')}
                        className="w-full flex items-center gap-3 px-2 py-2.5 rounded-lg hover:bg-theme-hover text-theme-primary transition-colors"
                    >
                        <ArrowLeftRight size={18} className="text-indigo-500" />
                        <span>Compare Laws</span>
                    </button>
                    <button className="w-full flex items-center gap-3 px-2 py-2.5 rounded-lg hover:bg-theme-hover text-theme-primary transition-colors">
                        <Scale size={18} className="text-theme-primary" />
                        <span>Legal Tools</span>
                    </button>
                    <button 
                        onClick={() => navigate('/cases')}
                        className="w-full flex items-center gap-3 px-2 py-2.5 rounded-lg hover:bg-theme-hover text-theme-primary transition-colors"
                    >
                        <Database size={18} className="text-amber-500" />
                        <span>Case Database (SC)</span>
                    </button>
                </div>

                {/* Group chats */}
                <div className="pt-1">
                    <h3 className="text-[12px] font-semibold text-theme-muted mb-1.5 px-2">Group chats</h3>
                    <div className="space-y-0.5">
                        <button className="w-full flex items-center justify-between px-2 py-2 rounded-lg bg-theme-hover text-theme-primary transition-colors">
                            <span className="truncate">LexAssist Platform</span>
                            <div className="w-5 h-5 rounded-full bg-[#E578AC] flex items-center justify-center text-[10px] font-bold text-white shrink-0 border border-theme-border/20">
                                TR
                            </div>
                        </button>
                        <button className="w-full flex items-center justify-between px-2 py-2 rounded-lg hover:bg-theme-hover text-theme-primary transition-colors">
                            <span className="truncate">LexAssist Platform</span>
                            <div className="w-5 h-5 rounded-full bg-theme-border/60 flex items-center justify-center text-[10px] text-theme-primary shrink-0 border border-theme-border">
                                <User size={12} />
                            </div>
                        </button>
                    </div>
                </div>

                {/* Your chats */}
                <div className="pt-1">
                    <h3 className="text-[12px] font-semibold text-theme-muted mb-1.5 px-2">Your chats</h3>
                    <div className="space-y-0.5">
                        <AnimatePresence>
                            {chats && chats.length > 0 ? (
                                chats.map((chat) => (
                                    <motion.div
                                        key={chat.id}
                                        className="relative group"
                                        initial={{ opacity: 0, x: -10 }}
                                        animate={{ opacity: 1, x: 0 }}
                                        exit={{ opacity: 0, scale: 0.95 }}
                                        transition={{ duration: 0.2 }}
                                    >
                                        {editingChatId === chat.id ? (
                                            <div className="flex items-center absolute inset-0 bg-theme-hover/90 z-10 px-2 rounded-lg gap-2">
                                                <input
                                                    ref={editInputRef}
                                                    value={tempTitle}
                                                    onChange={(e) => setTempTitle(e.target.value)}
                                                    onKeyDown={(e) => handleKeyDownRename(e, chat.id)}
                                                    onBlur={(e) => handleCommitRename(e, chat.id)}
                                                    className="w-full bg-transparent text-theme-primary text-[13px] outline-none border-b border-theme-primary/30 rounded-none focus:border-theme-primary py-0.5"
                                                />
                                                <button
                                                    onMouseDown={(e) => { e.preventDefault(); handleCommitRename(e, chat.id); }}
                                                    className="shrink-0 text-green-500 hover:text-green-400 p-0.5"
                                                >
                                                    <Check size={14} />
                                                </button>
                                                <button
                                                    onMouseDown={(e) => { e.preventDefault(); setEditingChatId(null); }}
                                                    className="shrink-0 text-red-500 hover:text-red-400 p-0.5"
                                                >
                                                    <X size={14} />
                                                </button>
                                            </div>
                                        ) : (
                                            <>
                                                <button
                                                    onClick={() => setCurrentChatId(chat.id)}
                                                    className={`w-full text-left px-2 py-2 rounded-lg text-theme-primary truncate text-[13px] transition-colors pr-12
                                                    ${currentChatId === chat.id ? 'bg-theme-hover/80 font-medium' : 'hover:bg-theme-hover'}`}
                                                >
                                                    {chat.title}
                                                </button>
                                                <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
                                                    <button
                                                        onClick={(e) => handleStartRename(e, chat)}
                                                        className="text-theme-muted hover:text-theme-primary p-1 rounded-md hover:bg-theme-border/50"
                                                        title="Rename Chat"
                                                    >
                                                        <Pencil size={12} />
                                                    </button>
                                                    <button
                                                        onClick={(e) => handleDeleteChat(e, chat.id)}
                                                        className="text-theme-muted hover:text-red-500 p-1 rounded-md hover:bg-theme-border/50"
                                                        title="Delete Chat"
                                                    >
                                                        <Trash2 size={12} />
                                                    </button>
                                                </div>
                                            </>
                                        )}
                                    </motion.div>
                                ))
                            ) : (
                                <div className="px-2 py-1 text-xs text-theme-muted italic">No previous chats</div>
                            )}
                        </AnimatePresence>
                    </div>
                </div>
            </div>

            {/* User Footer */}
            <div className="p-3 border-t border-theme-border/40">
                <button className="w-full flex items-center justify-between p-2 hover:bg-theme-hover rounded-lg transition-colors">
                    <div className="flex items-center gap-2.5">
                        <div className="w-8 h-8 rounded-full bg-[#E578AC] flex items-center justify-center text-white text-[13px] font-bold shrink-0 shadow-sm border border-theme-border/20">
                            Me
                        </div>
                        <div className="text-left leading-tight">
                            <div className="text-[14px] font-medium text-theme-primary truncate max-w-[100px]">
                                {(() => {
                                    try {
                                        const user = JSON.parse(localStorage.getItem("user"));
                                        return user ? user.full_name : "User";
                                    } catch { return "User"; }
                                })()}
                            </div>
                            <div className="text-[12px] text-theme-muted">Free plan</div>
                        </div>
                    </div>
                    <div className="px-2.5 py-1 text-[13px] font-semibold bg-transparent hover:bg-theme-border text-theme-primary rounded-full border border-theme-border transition-colors">
                        Upgrade
                    </div>
                </button>
            </div>
        </aside >
    )
}
