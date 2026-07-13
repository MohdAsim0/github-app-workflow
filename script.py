import base64
import asyncio
import time
from xmlrpc import client
import jwt
import httpx

# ==========================================
# 1. Configuration (Replace these values)
# ==========================================
APP_ID = "42632623"  # Replace with your GitHub App's App ID
INSTALLATION_ID = "1234455"  # Replace with your GitHub App's Installation ID
# replace with the path to your GitHub App's private key file
PRIVATE_KEY_PATH = "./asim.2026-07-10.private-key.pem"

# Replace with the repository you want to inspect
TARGET_OWNER = "target_user_name"
TARGET_REPO = "target_repo_name"
# TARGET_REPO = "FastApi-Crud"
# ==========================================
# 2. Authentication Logic
# ==========================================


def get_jwt(app_id: str, private_key_path: str) -> str:
    """Generates a JSON Web Token to authenticate the GitHub App itself."""
    with open(private_key_path, "rb") as cert:
        private_key = cert.read()

    now = int(time.time())
    payload = {
        "iat": now - 60,
        "exp": now + (10 * 60),
        "iss": app_id
    }

    return jwt.encode(payload, private_key, algorithm="RS256")


async def get_installation_token(client: httpx.AsyncClient, jwt_token: str, install_id: str) -> str:
    """Exchanges the JWT for an Installation Access Token for a specific tenant."""
    url = f"https://api.github.com/app/installations/{install_id}/access_tokens"
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {jwt_token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    response = await client.post(url, headers=headers)
    response.raise_for_status()
    return response.json()["token"]


async def list_installations(client: httpx.AsyncClient, jwt_token: str):
    """Shows every place your GitHub App is installed."""
    url = "https://api.github.com/app/installations"
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {jwt_token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    response = await client.get(url, headers=headers)
    response.raise_for_status()
    return response.json()

# ==========================================
# 3. Data Fetching Logic
# ==========================================


async def fetch_repo_details(client: httpx.AsyncClient, token: str, owner: str, repo: str):
    """Fetches general metadata about the repository."""
    url = f"https://api.github.com/repos/{owner}/{repo}"
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    response = await client.get(url, headers=headers)
    response.raise_for_status()
    return response.json()


async def fetch_pipeline_runs(client: httpx.AsyncClient, token: str, owner: str, repo: str):
    """Fetches the GitHub Actions workflow runs."""
    url = f"https://api.github.com/repos/{owner}/{repo}/actions/runs"
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    # Just grabbing the first page of results for the demo
    params = {"per_page": 10}

    response = await client.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()


async def fetch_commit_history(client: httpx.AsyncClient, token: str, owner: str, repo: str):
    """Fetches the recent commit history for the repository."""
    url = f"https://api.github.com/repos/{owner}/{repo}/commits"
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    # Optional: limit to the 5 most recent commits
    params = {"per_page": 5}

    response = await client.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()


async def fetch_all_branches(client: httpx.AsyncClient, token: str, owner: str, repo: str):
    """
    Fetches a list of all branches in the repository.
    """
    url = f"https://api.github.com/repos/{owner}/{repo}/branches"
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    response = await client.get(url, headers=headers)
    response.raise_for_status()

    # Extract just the branch names into a clean Python list
    branches = [branch["name"] for branch in response.json()]
    return branches

# push file to github repo using github api


async def push_file_to_github(
    client: httpx.AsyncClient,
    token: str,
    owner: str,
    repo: str,
    file_path: str,
    file_content: str,
    commit_message: str,
    branch: str = "main"
):
    """
    Creates or updates a file directly in a GitHub repository via the API.
    """
    url = f"https://api.github.com/repos/{owner}/{repo}/contents/{file_path}"
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    # 1. Check if the file already exists (to get its SHA if we are updating it)
    file_sha = None
    check_response = await client.get(url, headers=headers, params={"ref": branch})

    if check_response.status_code == 200:
        # File exists! We need to grab its SHA to perform an update
        file_sha = check_response.json().get("sha")
        print(f"File '{file_path}' exists. Preparing to update...")
    elif check_response.status_code == 404:
        print(
            f"File '{file_path}' does not exist. Preparing to create new file...")
    else:
        check_response.raise_for_status()

    # 2. Base64 encode the new content
    encoded_content = base64.b64encode(
        file_content.encode("utf-8")).decode("utf-8")

    # 3. Prepare the commit payload
    # payload = {
    #     "message": commit_message,
    #     "content": encoded_content,
    #     "branch": branch
    # }

    payload = {
        "message": commit_message,
        "content": encoded_content,
        "branch": branch,
        "committer": {
            "name": "Mohd Asim",
            "email": "your@email.com"
        },
        "author": {
            "name": "Mohd Asim",
            "email": "your@email.com"
        }
    }

    # If we are updating an existing file, the SHA is strictly required
    if file_sha:
        payload["sha"] = file_sha

    # 4. Push the commit!
    response = await client.put(url, headers=headers, json=payload)
    response.raise_for_status()

    result = response.json()
    new_commit_sha = result.get("commit", {}).get("sha")
    print(f"Successfully pushed! Commit SHA: {new_commit_sha}")

    return result

# Working with PRs


async def create_new_branch(client: httpx.AsyncClient, token: str, owner: str, repo: str, base_branch: str, new_branch_name: str):
    """
    Creates a new branch off the specified base_branch.
    """
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    # 1. Get the SHA of the latest commit on the base branch
    base_url = f"https://api.github.com/repos/{owner}/{repo}/git/refs/heads/{base_branch}"
    base_response = await client.get(base_url, headers=headers)
    base_response.raise_for_status()
    base_sha = base_response.json()["object"]["sha"]

    # 2. Create the new branch pointing to that SHA
    create_url = f"https://api.github.com/repos/{owner}/{repo}/git/refs"
    payload = {
        "ref": f"refs/heads/{new_branch_name}",
        "sha": base_sha
    }
    create_response = await client.post(create_url, headers=headers, json=payload)

    if create_response.status_code == 201:
        print(
            f"Branch '{new_branch_name}' created successfully from '{base_branch}'.")
    elif create_response.status_code == 422:  # Usually means it already exists
        print(f"Branch '{new_branch_name}' already exists.")
    else:
        create_response.raise_for_status()

    return base_sha


async def create_pull_request(client: httpx.AsyncClient, token: str, owner: str, repo: str, title: str, head_branch: str, base_branch: str, body: str = ""):
    """
    Creates a Pull Request from head_branch into base_branch.
    """
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls"
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    payload = {
        "title": title,
        "head": head_branch,
        "base": base_branch,
        "body": body
    }

    response = await client.post(url, headers=headers, json=payload)
    response.raise_for_status()

    pr_data = response.json()
    print(f"Created PR #{pr_data['number']}: {pr_data['html_url']}")
    return pr_data


async def list_pull_requests(client: httpx.AsyncClient, token: str, owner: str, repo: str, state: str = "open"):
    """
    Lists Pull Requests for the repository (state can be 'open', 'closed', or 'all').
    """
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls"
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    params = {"state": state}

    response = await client.get(url, headers=headers, params=params)
    response.raise_for_status()

    return response.json()


async def merge_pull_request(client: httpx.AsyncClient, token: str, owner: str, repo: str, pr_number: int, merge_title: str = ""):
    """
    Merges a specific Pull Request.
    """
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/merge"
    headers = {
        "Accept": "application/vnd.github.json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    payload = {
        "commit_title": merge_title or f"Merge PR #{pr_number}",
        "merge_method": "merge"  # can be 'merge', 'squash', or 'rebase'
    }

    response = await client.put(url, headers=headers, json=payload)
    response.raise_for_status()

    result = response.json()
    print(f"Successfully merged PR #{pr_number}: {result['message']}")
    return result

# 4. Main Execution


async def main():

    print("Starting GitHub App Integration Script...")

    # 1. Create the JWT
    print("\n[1/3] Generating JWT...")
    app_jwt = get_jwt(APP_ID, PRIVATE_KEY_PATH)
    # print(app_jwt)

    timeout = httpx.Timeout(
        connect=10.0,
        read=30.0,
        write=10.0,
        pool=10.0
    )

    async with httpx.AsyncClient(timeout=timeout) as client:
        print(
            f"[2/3] Exchanging JWT for Installation Token (ID: {INSTALLATION_ID})...")
        try:
            install_token = await get_installation_token(client, app_jwt, INSTALLATION_ID)
            # print(f"Installation Token: {install_token}")
        except httpx.HTTPStatusError as e:
            print(f"Auth Failed: {e.response.status_code} - {e.response.text}")
            return

        # 3. Fetch Data
        print(f"[3/3] Fetching data for {TARGET_OWNER}/{TARGET_REPO}...\n")

        try:
            # Fetch Repo Details
            repo_data = await fetch_repo_details(client, install_token, TARGET_OWNER, TARGET_REPO)
            # print(f"Repository Data: {repo_data}")
            print("--- Repository Details ---")
            print(f"Name: {repo_data.get('name')}")
            print(f"Private: {repo_data.get('private')}")
            print(f"Default Branch: {repo_data.get('default_branch')}")
            print(f"Language: {repo_data.get('language')}")
            print("-" * 25)

            # # Fetch Pipelines
            # pipelines = await fetch_pipeline_runs(client, install_token, TARGET_OWNER, TARGET_REPO)
            # # print(f"Pipeline Data: {pipelines}")
            # runs = pipelines.get("workflow_runs", [])
            # print(f"\n--- Recent Pipeline Runs ({len(runs)} found) ---")

            # for run in runs:
            #     print(
            #         f"[{run.get('status').upper()}] {run.get('name')} (Conclusion: {run.get('conclusion')})")
            #     print(f"  Triggered by: {run.get('actor', {}).get('login')}")
            #     print(f"  URL: {run.get('html_url')}")
            #     print()

            # # Fetch Commits
            # commits = await fetch_commit_history(client, install_token, TARGET_OWNER, TARGET_REPO)
            # print(f"\n--- Recent Commits ({len(commits)} found) ---")

            # for commit_data in commits:
            #     commit_info = commit_data.get("commit", {})
            #     author = commit_info.get("author", {}).get("name", "Unknown")
            #     message = commit_info.get("message", "No message")
            #     sha = commit_data.get("sha", "")[:7]  # Get short hash

            #     print(f"[{sha}] {message} (by {author})")

            # installs = await list_installations(client, app_jwt)
            # print(f"\n--- Installations ({len(installs)} found) ---")
            # for i in installs:
            #     print("ID:", i["id"])
            #     print("Login:", i["account"]["login"])
            #     # "User" or "Organization"
            #     print("Type:", i["account"]["type"])

            # # Fetch all branches
            # available_branches = await fetch_all_branches(client, install_token, TARGET_OWNER, TARGET_REPO)
            # print(f"\n--- Available Branches ({len(available_branches)}) ---")
            # for branch_name in available_branches:
            #     print(f"- {branch_name}")

            # # Define what you want to write
            # # The path where it will live on GitHub
            # # target_file_path = "data/automated_report.md"

            # # # 1. Read the local file you created on your computer
            # # with open("data/automated_report.md", "r") as file:
            # #     local_content = file.read()

            # # commit_msg = "docs: upload local file via API"

            # # print(f"\n[4/4] Pushing code to {target_file_path}...")

            # # directly content
            # file_content = """
            #     # Automated Report

            #     This file was generated directly from Python 🚀

            #     - No local file used
            #     - Pushed via GitHub API
            #     """

            # try:
            #     # await push_file_to_github(
            #     #     client,
            #     #     install_token,
            #     #     TARGET_OWNER,
            #     #     TARGET_REPO,
            #     #     target_file_path,
            #     #     local_content,  # Pass the local file's text here!
            #     #     commit_msg,
            #     #     branch='master'
            #     # )
            #     await push_file_to_github(
            #         client,
            #         install_token,
            #         TARGET_OWNER,
            #         TARGET_REPO,
            #         "abc/new_file.md",
            #         file_content,
            #         "pushing direct content",
            #         # branch="master"
            #         branch=repo_data.get('default_branch')
            #     )
            # except httpx.HTTPStatusError as e:
            #     print(
            #         f"Failed to push code: {e.response.status_code} - {e.response.text}")

            # ... (Previous code fetching Repo Details remains the same)

            default_branch = repo_data.get('default_branch')
            new_feature_branch = "feature-api-update-v1"

            print("\n--- PR Automation Workflow ---")

            # 1. Create a new branch off the default branch
            # await create_new_branch(
            #     client, install_token, TARGET_OWNER, TARGET_REPO,
            #     base_branch=default_branch,
            #     new_branch_name=new_feature_branch
            # )

            # 2. Push content directly to the NEW branch
            file_content = """
            # New Feature via API
            This file was pushed to a separate branch and merged via PR using the GitHub App!
            """
            await push_file_to_github(
                client, install_token, TARGET_OWNER, TARGET_REPO,
                file_path="docs/api-feature-doc.md",
                file_content=file_content,
                commit_message="Add new API feature documentation",
                branch=new_feature_branch
            )

            # 3. Create a Pull Request
            print(
                f"\n[4/6] Creating Pull Request from {new_feature_branch} to {default_branch}...")
            new_pr = await create_pull_request(
                client, install_token, TARGET_OWNER, TARGET_REPO,
                title="feat: Add new API documentation file",
                head_branch=new_feature_branch,
                base_branch=default_branch,
                body="This PR was generated programmatically via the Python httpx script."
            )

            pr_number = new_pr["number"]

            # 4. List Open PRs (Just to verify it's there)
            print("\n[5/6] Listing Open Pull Requests...")
            open_prs = await list_pull_requests(client, install_token, TARGET_OWNER, TARGET_REPO)
            for pr in open_prs:
                print(
                    f"- PR #{pr['number']}: {pr['title']} (Author: {pr['user']['login']})")

            # 5. Merge the Pull Request we just created
            print(f"\n[6/6] Merging Pull Request #{pr_number}...")
            await merge_pull_request(
                client, install_token, TARGET_OWNER, TARGET_REPO,
                pr_number=pr_number,
                merge_title=f"Merge programmatic PR #{pr_number}"
            )

        except httpx.HTTPStatusError as e:
            print(
                f"API Request Failed: {e.response.status_code} - {e.response.text}")

        except httpx.HTTPStatusError as e:
            print(
                f"API Request Failed: {e.response.status_code} - {e.response.text}")

if __name__ == "__main__":
    asyncio.run(main())
