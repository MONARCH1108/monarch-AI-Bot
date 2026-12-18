
import { useEffect, useRef, useState } from "react";
import { Avatar, Button, Input, Select } from "antd";
import {
    RobotOutlined,
    UserOutlined,
    CodeOutlined,
    BulbOutlined,
    FileTextOutlined,
    ReadOutlined,
    SendOutlined
} from "@ant-design/icons";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import monarchLogo from "../assets/monarch-logo-transparent.png";

import "highlight.js/styles/github-dark.css";
import "./ChatArea.css";

const { TextArea } = Input;

function ChatArea({
    chatTitle = null,
    messages = [],
    loading = false,
    sending = false,
    error = "",
    onSend,

    // MODEL PROPS
    availableModels = [],
    selectedModel,
    onModelChange,
    modelsLoading = false,
    modelsError = ""
}) {
    const [message, setMessage] = useState("");
    const networkCanvasRef = useRef(null);
    const pointerRef = useRef({ x: -1000, y: -1000, active: false });
    const drawNetworkRef = useRef(() => {});

    // Draw a real, animated node-and-edge web inside the center workspace.
    // Nearby edges and nodes brighten as the pointer moves over the canvas.
    useEffect(() => {
        const canvas = networkCanvasRef.current;
        const context = canvas?.getContext("2d");
        const workspace = canvas?.parentElement;
        if (!canvas || !context || !workspace) return undefined;

        const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
        let width = 0;
        let height = 0;
        let frameId = 0;
        let lastFrameTime = 0;
        let nodes = [];

        const resize = () => {
            const bounds = workspace.getBoundingClientRect();
            const ratio = Math.min(window.devicePixelRatio || 1, 2);
            width = bounds.width;
            height = bounds.height;
            canvas.width = Math.round(width * ratio);
            canvas.height = Math.round(height * ratio);
            canvas.style.width = `${width}px`;
            canvas.style.height = `${height}px`;
            context.setTransform(ratio, 0, 0, ratio, 0, 0);

            const count = Math.max(48, Math.min(150, Math.round((width * height) / 15000)));
            nodes = Array.from({ length: count }, () => ({
                x: Math.random() * width,
                y: Math.random() * height,
                vx: (Math.random() - 0.5) * 0.1,
                vy: (Math.random() - 0.5) * 0.1,
                nextDriftChange: performance.now() + 1800 + Math.random() * 4400,
                radius: 0.9 + Math.random() * 0.7,
                tone: Math.random() > 0.7 ? "gold" : "soft"
            }));
            drawNetworkRef.current(performance.now());
        };

        const draw = (time = 0) => {
            if (!width || !height) return;
            const elapsed = lastFrameTime ? Math.min(time - lastFrameTime, 34) : 16;
            lastFrameTime = time;
            context.clearRect(0, 0, width, height);

            if (!reducedMotion.matches) {
                const step = elapsed / 16;
                nodes.forEach((node) => {
                    if (time >= node.nextDriftChange) {
                        node.vx = Math.max(-0.075, Math.min(0.075, node.vx + (Math.random() - 0.5) * 0.045));
                        node.vy = Math.max(-0.075, Math.min(0.075, node.vy + (Math.random() - 0.5) * 0.045));
                        node.nextDriftChange = time + 1800 + Math.random() * 4400;
                    }
                    node.x += node.vx * step;
                    node.y += node.vy * step;
                    if (node.x < -8) node.x = width + 8;
                    if (node.x > width + 8) node.x = -8;
                    if (node.y < -8) node.y = height + 8;
                    if (node.y > height + 8) node.y = -8;
                });
            }

            const pointer = pointerRef.current;
            const connectionDistance = Math.min(185, Math.max(145, width * 0.1));
            nodes.forEach((node, index) => {
                for (let nextIndex = index + 1; nextIndex < nodes.length; nextIndex += 1) {
                    const other = nodes[nextIndex];
                    const dx = other.x - node.x;
                    const dy = other.y - node.y;
                    const distance = Math.hypot(dx, dy);
                    if (distance > connectionDistance) continue;

                    const proximity = 1 - distance / connectionDistance;
                    let alpha = 0.075 + proximity * 0.085;
                    let lineWidth = 0.55 + proximity * 0.18;
                    if (pointer.active) {
                        const midX = (node.x + other.x) / 2;
                        const midY = (node.y + other.y) / 2;
                        const cursorDistance = Math.hypot(pointer.x - midX, pointer.y - midY);
                        const highlight = Math.max(0, 1 - cursorDistance / 230);
                        alpha += highlight * 0.13;
                        lineWidth += highlight * 0.18;
                    }

                    context.beginPath();
                    context.moveTo(node.x, node.y);
                    context.lineTo(other.x, other.y);
                    context.strokeStyle = `rgba(199, 164, 94, ${Math.min(alpha, 0.88)})`;
                    context.lineWidth = lineWidth;
                    context.stroke();
                }
            });

            nodes.forEach((node) => {
                const distance = pointer.active ? Math.hypot(pointer.x - node.x, pointer.y - node.y) : Infinity;
                const highlight = Math.max(0, 1 - distance / 190);
                const radius = node.radius + highlight * 0.25;
                context.beginPath();
                context.arc(node.x, node.y, radius, 0, Math.PI * 2);
                context.fillStyle = node.tone === "gold"
                    ? `rgba(215, 180, 108, ${0.48 + highlight * 0.18})`
                    : `rgba(190, 184, 168, ${0.32 + highlight * 0.15})`;
                context.fill();
            });
        };

        drawNetworkRef.current = draw;
        const animate = (time) => {
            draw(time);
            if (!reducedMotion.matches) frameId = window.requestAnimationFrame(animate);
        };
        const startAnimation = () => {
            window.cancelAnimationFrame(frameId);
            lastFrameTime = 0;
            if (reducedMotion.matches) draw(performance.now());
            else frameId = window.requestAnimationFrame(animate);
        };

        const observer = new ResizeObserver(resize);
        observer.observe(workspace);
        window.addEventListener("resize", resize);
        reducedMotion.addEventListener?.("change", startAnimation);
        resize();
        startAnimation();

        return () => {
            window.cancelAnimationFrame(frameId);
            observer.disconnect();
            window.removeEventListener("resize", resize);
            reducedMotion.removeEventListener?.("change", startAnimation);
            drawNetworkRef.current = () => {};
        };
    }, []);

    // Track the pointer only inside the central chat workspace so its gold
    // constellation highlight never reaches either sidebar.
    const handleWorkspacePointerMove = (event) => {
        const bounds = event.currentTarget.getBoundingClientRect();
        pointerRef.current = {
            x: event.clientX - bounds.left,
            y: event.clientY - bounds.top,
            active: true
        };
        if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
            drawNetworkRef.current(performance.now());
        }
    };

    const handleWorkspacePointerLeave = () => {
        pointerRef.current.active = false;
        if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
            drawNetworkRef.current(performance.now());
        }
    };

    // BLOCK 1: HANDLE MESSAGE INPUT
    const handleMessageChange = (event) => {
        setMessage(event.target.value);
    };

    // BLOCK 2: HANDLE MESSAGE SUBMISSION
    const handleSendMessage = async () => {
        const cleanMessage = message.trim();

        if (
            !cleanMessage ||
            !onSend ||
            sending ||
            loading ||
            modelsLoading ||
            !selectedModel
        ) {
            return;
        }

        try {
            const result = await onSend(cleanMessage);

            // Clear input only when submission succeeds
            if (result !== false) {
                setMessage("");
            }
        } catch {
            // Preserve the message if submission fails.
            // Error display is managed by the parent.
        }
    };

    // BLOCK 3: HANDLE ENTER KEY
    const handleKeyDown = (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            handleSendMessage();
        }
    };

    // BLOCK 4: SUGGESTION CARDS
    const suggestions = [
        {
            icon: <CodeOutlined />,
            title: "Code & Development",
            description: "Build, debug and understand code"
        },
        {
            icon: <BulbOutlined />,
            title: "Brainstorm Ideas",
            description: "Explore ideas and creative solutions"
        },
        {
            icon: <FileTextOutlined />,
            title: "Writing & Analysis",
            description: "Create, improve and analyse content"
        },
        {
            icon: <ReadOutlined />,
            title: "Learn Something",
            description: "Understand complex topics"
        }
    ];

    // BLOCK 5: DYNAMIC MODEL OPTIONS
    const modelOptions = availableModels.map((model) => ({
        value: model.id,
        label: model.id,
        title: model.id
    }));

    // BLOCK 6: DETERMINE CHAT SCREEN
    const showWelcomeScreen =
        !chatTitle && messages.length === 0;

    // BLOCK 7: MODEL SELECTOR PLACEHOLDER
    const modelPlaceholder = modelsLoading
        ? "Loading models..."
        : "Choose your LLM model";

    return (
        <div
            className="chat-area"
            onPointerMove={handleWorkspacePointerMove}
            onPointerLeave={handleWorkspacePointerLeave}
        >
            <canvas ref={networkCanvasRef} className="chat-network-canvas" aria-hidden="true" />

            {/* BLOCK 1: CHAT HEADER */}
            <header className="chat-header">
                <div className="chat-header-info">

                    <div className="chat-header-icon">
                        <RobotOutlined />
                    </div>

                    <div className="chat-header-details">
                        <span className="chat-header-title">
                            {chatTitle || "Monarch AI"}
                        </span>

                        <span className="chat-header-status">
                            <span className="status-indicator" />
                            AI Assistant
                        </span>
                    </div>

                </div>
            </header>

            {/* BLOCK 2: CHAT MESSAGE CONTAINER */}
            <main className="chat-content">

                {showWelcomeScreen ? (

                    /* BLOCK 3: WELCOME SCREEN */
                    <div className="chat-welcome">

                        <div className="welcome-icon">
                            <img
                                className="welcome-logo"
                                src={monarchLogo}
                                alt="Monarch"
                            />
                        </div>

                        <h1>
                            How can I help you today?
                        </h1>

                        <p className="welcome-description">
                            Ask questions, explore ideas, or work
                            through a problem with Monarch AI.
                        </p>

                        <div className="suggestion-grid">
                            {suggestions.map((item) => (
                                <div
                                    className="suggestion-card"
                                    key={item.title}
                                >
                                    <div className="suggestion-icon">
                                        {item.icon}
                                    </div>

                                    <div className="suggestion-content">
                                        <span className="suggestion-title">
                                            {item.title}
                                        </span>

                                        <span className="suggestion-description">
                                            {item.description}
                                        </span>
                                    </div>
                                </div>
                            ))}
                        </div>

                    </div>

                ) : (

                    /* BLOCK 4: CONVERSATION MESSAGES */
                    <div className="chat-messages">

                        {loading && (
                            <div className="chat-loading">
                                Loading conversation...
                            </div>
                        )}

                        {!loading && error && (
                            <div className="chat-error">
                                {error}
                            </div>
                        )}

                        {!loading &&
                            !error &&
                            messages.length === 0 && (
                                <div className="chat-loading">
                                    No messages in this conversation yet.
                                </div>
                            )}

                        {!loading &&
                            !error &&
                            messages.map((item, index) => (
                                <div
                                    className="message-pair"
                                    key={`${item.created_at || "message"}-${index}`}
                                >

                                    {/* USER MESSAGE */}
                                    <div className="message-row user-message">

                                        <div className="message-body">
                                            <div className="message-role">
                                                You
                                            </div>

                                            <div className="message-text">
                                                {item.question}
                                            </div>
                                        </div>

                                        <Avatar
                                            className="message-avatar user-avatar"
                                            icon={<UserOutlined />}
                                        />

                                    </div>

                                    {/* AI RESPONSE WITH MARKDOWN */}
                                    <div className="message-row assistant-message">

                                        <Avatar
                                            className="message-avatar assistant-avatar"
                                            icon={<RobotOutlined />}
                                        />

                                        <div className="message-body">

                                            <div className="message-role">
                                                Monarch AI
                                            </div>

                                            <div className="message-text markdown-content">
                                                <ReactMarkdown
                                                    remarkPlugins={[remarkGfm]}
                                                    rehypePlugins={[rehypeHighlight]}
                                                    components={{
                                                        a: ({
                                                            href,
                                                            children,
                                                            ...props
                                                        }) => (
                                                            <a
                                                                href={href}
                                                                target="_blank"
                                                                rel="noopener noreferrer"
                                                                {...props}
                                                            >
                                                                {children}
                                                            </a>
                                                        )
                                                    }}
                                                >
                                                    {item.answer || ""}
                                                </ReactMarkdown>
                                            </div>

                                            {item.model && (
                                                <div className="message-model">
                                                    {item.model}
                                                </div>
                                            )}

                                        </div>
                                    </div>

                                </div>
                            ))}

                        {/* BLOCK 5: SENDING INDICATOR */}
                        {sending && (
                            <div className="chat-loading">
                                Monarch AI is thinking...
                            </div>
                        )}

                    </div>
                )}

            </main>

            {/* BLOCK 6: MESSAGE COMPOSER */}
            <footer className="chat-footer">

                <div className="message-composer">

                    {/* BLOCK 7: MODEL SELECTION */}
                    <div className="composer-model-section">

                        <label
                            className="composer-model-label"
                            htmlFor="monarch-model-selector"
                        >
                            Choose your LLM model
                        </label>

                        <Select
                            id="monarch-model-selector"
                            className="model-selector"
                            popupClassName="chat-model-dropdown"
                            placeholder={modelPlaceholder}
                            value={selectedModel || undefined}
                            options={modelOptions}
                            onChange={onModelChange}
                            loading={modelsLoading}
                            disabled={
                                modelsLoading ||
                                availableModels.length === 0
                            }
                            showSearch
                            optionFilterProp="label"
                            notFoundContent={
                                modelsLoading
                                    ? "Loading models..."
                                    : modelsError || "No models available"
                            }
                            popupMatchSelectWidth={true}
                            listHeight={300}
                            title={selectedModel || ""}
                        />

                        {modelsError && (
                            <span className="model-error">
                                {modelsError}
                            </span>
                        )}

                    </div>

                    {/* BLOCK 8: MESSAGE INPUT */}
                    <TextArea
                        className="message-input"
                        placeholder="Message Monarch AI..."
                        autoSize={{
                            minRows: 1,
                            maxRows: 5
                        }}
                        value={message}
                        onChange={handleMessageChange}
                        onKeyDown={handleKeyDown}
                        disabled={sending || loading}
                    />

                    {/* BLOCK 9: COMPOSER ACTIONS */}
                    <div className="composer-actions">

                        <div className="composer-tools">
                            {/* Reserved for future composer functionality */}
                        </div>

                        <Button
                            type="primary"
                            className="send-button"
                            icon={<SendOutlined />}
                            onClick={handleSendMessage}
                            loading={sending}
                            disabled={
                                !message.trim() ||
                                !onSend ||
                                sending ||
                                loading ||
                                modelsLoading ||
                                !selectedModel
                            }
                        />

                    </div>

                </div>

                <p className="chat-disclaimer">
                    Monarch AI can make mistakes. Verify important information.
                </p>

            </footer>

        </div>
    );
}

export default ChatArea;
