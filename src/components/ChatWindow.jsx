import { useState, useRef, useEffect } from 'react'
import MessageBubble from './MessageBubble'
import InputArea from './InputArea'
import { motion, AnimatePresence } from 'framer-motion'
import API_BASE_URL from '../api_config'
import { Edit3, BookOpen, FileText, Scale, ThumbsUp, ThumbsDown, AlertTriangle, Shield, Car, Briefcase } from 'lucide-react'

export default function ChatWindow({ messages, setMessages, currentChatId, setCurrentChatId, refreshChats, language, onDocumentUpload, aiPersona }) {
    const messagesEndRef = useRef(null)
    // Track which log entries have already received user feedback {logId: rating}
    const [feedbackGiven, setFeedbackGiven] = useState({})

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }

    useEffect(() => {
        scrollToBottom()
    }, [messages])

    const handleSend = async (text, isSystem = false, documentContext = null) => {
        if (!text.trim()) return

        const userMsg = {
            id: Date.now(),
            sender: isSystem ? 'system' : 'user',
            text,  // Always show ONLY the clean question text in the chat UI
            hasAttachment: !!documentContext  // Flag for UI badge
        }

        setMessages(prev => [...prev, userMsg])

        if (isSystem) return; // Do not trigger AI response for system notifications

        // Setup empty AI message for loading state mapping
        const aiMsgId = Date.now() + 1
        setMessages(prev => [...prev, {
            id: aiMsgId,
            sender: 'ai',
            text: '...',
            citations: []
        }])

        try {
            const payload = {
                query: text,
                chat_id: currentChatId,
                jurisdiction: "India",
                language: language,
                ai_persona: aiPersona || "Helpful Paralegal"
            }
            if (documentContext) {
                payload.document_context = documentContext
            }

            // 60 second timeout for LLM queries (large document contexts take time)
            const controller = new AbortController()
            const timeoutId = setTimeout(() => controller.abort(), 60000)

            const token = localStorage.getItem("token") || "";
            const response = await fetch(`${API_BASE_URL}/query`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify(payload),
                signal: controller.signal
            });
            clearTimeout(timeoutId)

            if (!response.ok) {
                const errText = await response.text();
                let errDetail = errText;
                try { errDetail = JSON.parse(errText).detail || errText; } catch(e) {}
                throw new Error(`API Error ${response.status}: ${errDetail}`);
            }

            const data = await response.json()

            // Update chat session memory IDs dynamically
            if (data.chat_id && data.chat_id !== currentChatId) {
                setCurrentChatId(data.chat_id)
                refreshChats()
            }

            // Replace the loading message with actual backend response
            setMessages(prev => prev.map(msg =>
                msg.id === aiMsgId ? { ...msg, text: data.answer, citations: data.citations, log_id: data.log_id } : msg
            ))

        } catch (error) {
            console.error("Error communicating with backend:", error)
            setMessages(prev => prev.map(msg =>
                msg.id === aiMsgId ? { ...msg, text: `Error: ${error.message}. Ensure the Python server is running!` } : msg
            ))
        }
    }

    const handleEditMessage = async (messageId, newText) => {
        if (!newText.trim()) return

        // Find the index of the edited message
        const msgIndex = messages.findIndex(m => m.id === messageId)
        if (msgIndex === -1) return

        // Remove the edited message and everything after it (the old AI response)
        const previousMessages = messages.slice(0, msgIndex)
        setMessages(previousMessages)

        // Now re-send with the corrected text (reuses handleSend logic)
        const userMsg = {
            id: Date.now(),
            sender: 'user',
            text: newText
        }
        setMessages(prev => [...prev, userMsg])

        const aiMsgId = Date.now() + 1
        setMessages(prev => [...prev, {
            id: aiMsgId,
            sender: 'ai',
            text: '...',
            citations: []
        }])

        try {
            const token = localStorage.getItem("token") || "";
            const response = await fetch(`${API_BASE_URL}/query`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({
                    query: newText,
                    chat_id: currentChatId,
                    jurisdiction: "India",
                    language: language,
                    ai_persona: aiPersona || "Helpful Paralegal"
                })
            });

            if (!response.ok) {
                const errText = await response.text();
                let errDetail = errText;
                try { errDetail = JSON.parse(errText).detail || errText; } catch(e) {}
                throw new Error(`API Error ${response.status}: ${errDetail}`);
            }
            const data = await response.json()

            if (data.chat_id && data.chat_id !== currentChatId) {
                setCurrentChatId(data.chat_id)
                refreshChats()
            }

            setMessages(prev => prev.map(msg =>
                msg.id === aiMsgId ? { ...msg, text: data.answer, citations: data.citations } : msg
            ))
        } catch (error) {
            console.error("Error communicating with backend:", error)
            setMessages(prev => prev.map(msg =>
                msg.id === aiMsgId ? { ...msg, text: `Error: ${error.message}. Ensure the Python server is running!` } : msg
            ))
        }
    }

    const handleFeedback = async (logId, rating) => {
        if (!logId || feedbackGiven[logId] !== undefined) return
        try {
            const token = localStorage.getItem("token") || ""
            const res = await fetch(`${API_BASE_URL}/feedback/${logId}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
                body: JSON.stringify({ rating })
            })
            if (res.ok) {
                setFeedbackGiven(prev => ({ ...prev, [logId]: rating }))
            }
        } catch (e) {
            console.error('Failed to submit feedback:', e)
        }
    }

    const handleDeleteMessage = async (messageId) => {
        // Optimistically remove from UI
        setMessages(prev => prev.filter(m => m.id !== messageId))

        try {
            const token = localStorage.getItem("token") || ""
            await fetch(`${API_BASE_URL}/messages/${messageId}`, {
                method: 'DELETE',
                headers: { "Authorization": `Bearer ${token}` }
            })
        } catch (error) {
            console.error("Failed to delete message:", error)
        }
    }

    return (
        <div className="flex flex-col h-full bg-theme-main transition-colors duration-300">
            <div className="flex-1 overflow-y-auto custom-scrollbar flex flex-col">
                <AnimatePresence mode="wait">
                    {messages.length === 0 ? (
                        <motion.div
                            key="empty-state"
                            initial={{ opacity: 0, scale: 0.95 }}
                            animate={{ opacity: 1, scale: 1 }}
                            exit={{ opacity: 0, scale: 0.95, transition: { duration: 0.2 } }}
                            transition={{ duration: 0.4 }}
                            className="flex-1 flex flex-col items-center justify-center pt-8 pb-12 px-6 max-w-3xl mx-auto w-full"
                        >
                            <motion.div
                                className="w-16 h-16 rounded-full border border-theme-border flex items-center justify-center text-theme-primary mb-6 shadow-sm bg-theme-hover/20"
                                whileHover={{ rotate: 15, scale: 1.1 }}
                            >
                                <span className="text-3xl">⚖️</span>
                            </motion.div>
                            <motion.h2
                                initial={{ y: 10, opacity: 0 }}
                                animate={{ y: 0, opacity: 1 }}
                                transition={{ delay: 0.1, duration: 0.4 }}
                                className="text-[28px] md:text-[32px] font-semibold text-theme-primary mb-12 text-center"
                            >
                                How can I help you today?
                            </motion.h2>

                            {/* Suggestion Cards Grid */}
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 w-full max-w-3xl">
                                <motion.button
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ delay: 0.2, duration: 0.4 }}
                                    onClick={() => handleSend("Someone stole my bike from the parking lot")}
                                    className="p-4 rounded-xl border border-theme-border/60 bg-theme-hover/30 hover:bg-theme-hover/80 text-left transition-colors group flex flex-col gap-2 relative overflow-hidden"
                                >
                                    <div className="text-theme-primary font-medium text-[14px]">Someone stole my bike</div>
                                    <div className="text-theme-muted text-[13px]">Find applicable laws & punishment</div>
                                    <div className="absolute top-4 right-4 text-theme-muted opacity-0 group-hover:opacity-100 transition-opacity">
                                        <Shield size={16} />
                                    </div>
                                </motion.button>

                                <motion.button
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ delay: 0.3, duration: 0.4 }}
                                    onClick={() => handleSend("A person threatened me with a knife and took my wallet")}
                                    className="p-4 rounded-xl border border-theme-border/60 bg-theme-hover/30 hover:bg-theme-hover/80 text-left transition-colors group flex flex-col gap-2 relative overflow-hidden"
                                >
                                    <div className="text-theme-primary font-medium text-[14px]">Threatened with a knife & robbed</div>
                                    <div className="text-theme-muted text-[13px]">Analyze the crime & legal remedies</div>
                                    <div className="absolute top-4 right-4 text-theme-muted opacity-0 group-hover:opacity-100 transition-opacity">
                                        <AlertTriangle size={16} />
                                    </div>
                                </motion.button>

                                <motion.button
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ delay: 0.4, duration: 0.4 }}
                                    onClick={() => handleSend("A drunk driver hit my car and ran away without stopping")}
                                    className="p-4 rounded-xl border border-theme-border/60 bg-theme-hover/30 hover:bg-theme-hover/80 text-left transition-colors group flex flex-col gap-2 relative overflow-hidden hidden md:flex"
                                >
                                    <div className="text-theme-primary font-medium text-[14px]">Drunk driver hit & run accident</div>
                                    <div className="text-theme-muted text-[13px]">Laws for drunk driving & hit and run</div>
                                    <div className="absolute top-4 right-4 text-theme-muted opacity-0 group-hover:opacity-100 transition-opacity">
                                        <Car size={16} />
                                    </div>
                                </motion.button>

                                <motion.button
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ delay: 0.5, duration: 0.4 }}
                                    onClick={() => handleSend("My employer hasn't paid my salary for 3 months")}
                                    className="p-4 rounded-xl border border-theme-border/60 bg-theme-hover/30 hover:bg-theme-hover/80 text-left transition-colors group flex flex-col gap-2 relative overflow-hidden hidden md:flex"
                                >
                                    <div className="text-theme-primary font-medium text-[14px]">Employer not paying salary</div>
                                    <div className="text-theme-muted text-[13px]">Legal rights & actions you can take</div>
                                    <div className="absolute top-4 right-4 text-theme-muted opacity-0 group-hover:opacity-100 transition-opacity">
                                        <Briefcase size={16} />
                                    </div>
                                </motion.button>
                            </div>
                        </motion.div>
                    ) : (
                        <motion.div
                            key="chat-messages"
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="w-full pt-8 pb-4"
                        >
                            {messages.map(msg => (
                                <div key={msg.id}>
                                    <MessageBubble message={msg} onEditMessage={handleEditMessage} onDeleteMessage={handleDeleteMessage} />
                                    {/* 👍/👎 Feedback buttons – only show for AI messages that have a log_id */}
                                    {msg.sender === 'ai' && msg.log_id && msg.text !== '...' && (
                                        <div className="flex items-center gap-2 pl-12 pb-2 -mt-1">
                                            <span className="text-[11px] text-theme-muted">Was this helpful?</span>
                                            <button
                                                id={`thumbs-up-${msg.log_id}`}
                                                onClick={() => handleFeedback(msg.log_id, 1)}
                                                disabled={feedbackGiven[msg.log_id] !== undefined}
                                                className={`p-1 rounded-md transition-all ${
                                                    feedbackGiven[msg.log_id] === 1
                                                        ? 'text-green-500 bg-green-500/10'
                                                        : feedbackGiven[msg.log_id] === 0
                                                        ? 'text-theme-muted/30 cursor-default'
                                                        : 'text-theme-muted hover:text-green-500 hover:bg-green-500/10 cursor-pointer'
                                                }`}
                                                title="Good answer"
                                            >
                                                <ThumbsUp size={14} strokeWidth={feedbackGiven[msg.log_id] === 1 ? 2.5 : 1.5} />
                                            </button>
                                            <button
                                                id={`thumbs-down-${msg.log_id}`}
                                                onClick={() => handleFeedback(msg.log_id, 0)}
                                                disabled={feedbackGiven[msg.log_id] !== undefined}
                                                className={`p-1 rounded-md transition-all ${
                                                    feedbackGiven[msg.log_id] === 0
                                                        ? 'text-red-400 bg-red-400/10'
                                                        : feedbackGiven[msg.log_id] === 1
                                                        ? 'text-theme-muted/30 cursor-default'
                                                        : 'text-theme-muted hover:text-red-400 hover:bg-red-400/10 cursor-pointer'
                                                }`}
                                                title="Bad answer"
                                            >
                                                <ThumbsDown size={14} strokeWidth={feedbackGiven[msg.log_id] === 0 ? 2.5 : 1.5} />
                                            </button>
                                        </div>
                                    )}
                                </div>
                            ))}
                            <div ref={messagesEndRef} className="h-4" />
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>

            <div className="px-4 md:px-6 pb-4 pt-2 bg-theme-main w-full max-w-4xl mx-auto flex flex-col justify-end transition-colors duration-300">
                <InputArea onSend={handleSend} onDocumentUpload={onDocumentUpload} />
                <p className="text-[11px] text-center text-theme-muted mt-2.5 font-medium px-4">
                    ChatGPT/LexAssist can make mistakes. Check important info. Your personal memory is never used in group chats.
                </p>
            </div>
        </div>
    )
}
