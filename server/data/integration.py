from langchain_core.tools import tool
from data.hackerNews.HackerNews import (
    search_hacker_news,
    fetch_hacker_news_comments,
    get_more_hacker_news_comments,
    clean_output,
)

@tool
def hacker_news_search(
    query: str = None,
    start_date: str = None,
    end_date: str = None,
    hits_per_page: int = 10,
) -> list:
    """
    Search Hacker News stories using an optional keyword and date range.
    Use YYYY-MM-DD for start_date and end_date.
    If no query is provided, retrieve the latest stories.
    Returns story IDs, headlines, links, dates, authors, points and comments.
    """
    results = search_hacker_news(
        query=query,
        start_date=start_date,
        end_date=end_date,
        hits_per_page=hits_per_page,
    )
    if results is None:
        return []
    return clean_output(results)

@tool
def hacker_news_fetch_comments(
    story_id: int,
    limit: int = 5,
    offset: int = 0,
) -> list:
    """
    Fetch comments for a Hacker News story using its story ID.
    Supports pagination through limit and offset.
    """
    comments = fetch_hacker_news_comments(
        story_id=story_id,
        limit=limit,
        offset=offset,
    )
    if comments is None:
        return []
    return clean_output(comments)

@tool
def hacker_news_get_more_comments(
    story_id: int,
    offset: int = 5,
    limit: int = 5,
) -> list:
    """
    Retrieve another batch of comments for a Hacker News story.
    Increase offset to retrieve subsequent batches.
    """
    comments = get_more_hacker_news_comments(
        story_id=story_id,
        offset=offset,
        limit=limit,
    )
    if comments is None:
        return []
    return clean_output(comments)
HACKER_NEWS_TOOLS = [
    hacker_news_search,
    hacker_news_fetch_comments,
    hacker_news_get_more_comments,
]
def get_integration_tools():
    """
    Return the available integration tools.
    """
    return list(HACKER_NEWS_TOOLS)


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    from langchain_groq import ChatGroq
    from langchain_core.messages import HumanMessage, SystemMessage
    from langgraph.prebuilt import ToolNode
    from langgraph.graph import StateGraph, START, END, MessagesState
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY is not configured")
    tools = get_integration_tools()
    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        temperature=0,
        api_key=api_key,
    )
    llm_with_tools = llm.bind_tools(tools)
    tool_node = ToolNode(tools)
    messages = [
        SystemMessage(content="You are a news research assistant. Use the available Hacker News tools to retrieve current stories when asked. Do not invent news."),
        HumanMessage(content="Find the latest 3 NVIDIA-related stories on Hacker News and summarize them.")
    ]
    print("\nSending request to Groq...")
    ai_response = llm_with_tools.invoke(messages)
    print("\nGroq response:")
    print(ai_response.content)
    if ai_response.tool_calls:
        print("\nTool calls requested by Groq:")
        for tool_call in ai_response.tool_calls:
            print(f"- {tool_call['name']}: {tool_call['args']}")
        messages.append(ai_response)
        builder = StateGraph(MessagesState)
        builder.add_node("tools", tool_node)
        builder.add_edge(START, "tools")
        builder.add_edge("tools", END)
        tool_graph = builder.compile()
        tool_results = tool_graph.invoke({"messages": [ai_response]})
        messages.extend(tool_results["messages"][1:])
        print("\nTool execution completed.")
        for tool_result in tool_results["messages"]:
            print(f"Tool: {tool_result.name}")
            print(f"Result: {str(tool_result.content)[:2000]}")
        print("\nSending tool results back to Groq...")
        final_response = llm.invoke(messages)
        print("\nFinal Groq response:")
        print(final_response.content)
    else:
        print("\nGroq did not request a tool call.")
        print("Response:", ai_response.content)