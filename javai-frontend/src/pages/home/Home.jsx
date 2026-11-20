import './Home.css';
import { Sidebar } from '../../components/Sidebar.jsx';
import { ChatMessage } from '../../components/ChatMessage.jsx';
import { ErrorToast } from '../../components/ErrorToast.jsx';
import { useContext, useEffect, useState, useRef, useCallback } from 'react';
import api from '../../api/axiosConfig.js';
import AuthContext from '../../context/AuthContext.jsx';
import { formatTime } from '../../utils/formatTime.js';

// Max time to wait for the AI's answer before giving up.
const CHAT_REQUEST_TIMEOUT_MS = 75000;

export function Home() {
    const { token, isProfessor } = useContext(AuthContext);
    const chatContainerRef = useRef(null);

    const [conversations, setConversations] = useState([]);
    const [currentConvId, setCurrentConvId] = useState(null);
    const [messages, setMessages] = useState([]);
    const [inputValue, setInputValue] = useState("");
    const [isSending, setIsSending] = useState(false); // for preventing new messages while the AI is answering
    const [chatError, setChatError] = useState(null);

    const clearChatError = useCallback(() => setChatError(null), []);

    //GET all conversations
    useEffect(() => {
        const fetchConversations = async () => {
            try {
                const response = await api.get('/chat/');
                setConversations(response.data);
            } catch (error) {
                console.error("Σφάλμα στην φόρτωση συζητήσεων: ", error);
            }
        };

        if (token) {
            fetchConversations();

        }
    }, [token]);

    //GET a conversation's messages
    useEffect(() => {
        const fetchMessages = async (conversation_id) => {
            try {
                const response = await api.get(`/chat/${conversation_id}/messages`);
                setMessages(response.data);
            } catch (error) {
                console.error("Σφάλα στην φόρτωση μηνυμάτων: ", error);
            }
        };

        if (currentConvId !== null) {
            fetchMessages(currentConvId);
        }
    }, [currentConvId]);

    useEffect(() => {
        const containerElem = chatContainerRef.current;
        if (containerElem) {
            containerElem.scrollTop = containerElem.scrollHeight;
        }
    }, [messages, isSending]);

    const handleNewChat = () => {
        setCurrentConvId(null);
        setMessages([]);
    }

    //POST a new message or create a new conversation if currentConvId === null
    const handleSendMessage = async () => {
        if (inputValue.trim() === "" || isSending) return;

        const userText = inputValue;
        setInputValue("");
        setIsSending(true);

        // For adding the user's message instantly on the screen 
        const tempUserMsg = {
            id: crypto.randomUUID(), //temporary ID for showing the message instanly on screen
            sender_role: "user",
            content: userText,
            created_at: new Date().toISOString()
        };
        setMessages((prev) => [...prev, tempUserMsg]);

        try {
            const payload = {
                conversation_id: currentConvId ?? 0,
                user_text: userText
            }

            const endpoint = isProfessor ? '/chat/professor' : '/chat/';
            const response = await api.post(endpoint, payload, { timeout: CHAT_REQUEST_TIMEOUT_MS });
            const modelMsg = {
                id: crypto.randomUUID(),
                sender_role: "model",
                content: response.data.ai_response,
                created_at: new Date().toISOString()
            };
            setMessages((prev) => [...prev, modelMsg]);

            if (currentConvId === null) {
                const newConv = {
                    id: response.data.conversation_id,
                    title: response.data.title
                }
                setConversations((prev) => [newConv, ...prev]);
                setCurrentConvId(response.data.conversation_id);
            } else {
                setConversations((prev) => {
                    const conv = prev.find((c) => c.id === currentConvId);
                    if (!conv) return prev;
                    return [conv, ...prev.filter((c) => c.id !== currentConvId)];
                });
            }
        } catch (error) {
            console.error("Σφάλμα κατά την αποστολή: ", error);

            setMessages((prev) => prev.filter((msg) => msg.id !== tempUserMsg.id));
            setInputValue((current) => current || userText);

            let errorText;
            if (error.code === 'ECONNABORTED') {
                errorText = "Το AI άργησε πολύ να απαντήσει. Παρακαλώ δοκιμάστε ξανά.";
            } else if (!error.response) {
                errorText = "Δεν υπάρχει σύνδεση με τον server. Παρακαλώ δοκιμάστε ξανά.";
            } else if (error.response.status === 503) {
                errorText = "Το AI είναι απασχολημένο αυτή τη στιγμή και δεν μπορεί να απαντήσει. Παρακαλώ δοκιμάστε ξανά σε λίγο.";
            } else {
                const detail = error.response.data?.detail;
                errorText = typeof detail === 'string' ? detail : "Παρουσιάστηκε σφάλμα κατά την αποστολή του μηνύματος.";
            }
            setChatError({ id: crypto.randomUUID(), text: errorText });
        } finally {
            setIsSending(false);
        }
    };

    //DELETE a conversation 
    const handleDeleteConversation = async (idToDelete) => {
        try {
            await api.delete(`/chat/${idToDelete}`);
            setConversations((prev) => prev.filter(conv => conv.id !== idToDelete));

            if (currentConvId === idToDelete) {
                handleNewChat();
            }
        } catch (error) {
            console.error("Σφάλμα κατά την διαγραφή: ", error);
        }
    };

    if (!token) return null;

    return (
        <div className="home-layout">
            <Sidebar
                mode="chat"
                items={conversations}
                currentId={currentConvId}
                setCurrentId={setCurrentConvId}
                handleNewAction={handleNewChat}
                handleDeleteItem={handleDeleteConversation}
            />

            <main className="main-chat-area">
                <div className="chat-messages" ref={chatContainerRef}>
                    {messages.map((msg) => (
                        <ChatMessage
                            key={msg.id}
                            sender_role={msg.sender_role}
                            content={msg.content}
                            time={formatTime(msg.created_at)}
                        />
                    ))}

                    {isSending && <ChatMessage sender_role="model" isLoading={true} />}
                </div>

                <div className="input-wrapper">
                    <textarea
                        className="chat-input"
                        placeholder="Γράψτε ένα μήνυμα..."
                        value={inputValue}
                        onChange={(e) => setInputValue(e.target.value)}
                        onKeyDown={(e) => {
                            if (e.key === 'Enter' && !e.shiftKey) {
                                e.preventDefault();
                                handleSendMessage();
                            }
                        }}
                        disabled={isSending}
                    />
                    <button
                        className="send-btn"
                        onClick={handleSendMessage}
                        disabled={isSending}
                    >
                        &#10148;
                    </button>
                </div>
            </main>

            <ErrorToast
                key={chatError?.id}
                message={chatError?.text}
                onClose={clearChatError}
                duration={5000}
            />
        </div>
    )

}