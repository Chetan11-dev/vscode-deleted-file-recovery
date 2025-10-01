import os
import json
import urllib.parse

def clean_file(resource_path):
    # Decoding the URL-encoded path and removing the 'file:///' prefix
    decoded_path = urllib.parse.unquote(resource_path.lstrip("file:///"))

    # Handle VSCode/Cursor remote paths (e.g., "ssh-remote+hostname/actual/path")
    # These have format: "vscode-remote://ssh-remote%2Bhostname/actual/path"
    # or after decoding: "ssh-remote+hostname/actual/path"
    if decoded_path.startswith("vscode-remote://"):
        # Remove the vscode-remote:// prefix
        decoded_path = decoded_path.replace("vscode-remote://", "")
        # URL decode the hostname part (e.g., ssh-remote%2Bhostname becomes ssh-remote+hostname)
        decoded_path = urllib.parse.unquote(decoded_path)

    # Check if this is a remote path (contains ssh-remote, dev-container, wsl-remote, etc.)
    if any(prefix in decoded_path for prefix in ['ssh-remote+', 'dev-container+', 'wsl+', 'wsl-remote+']):
        # Find the first '/' after the remote identifier
        first_slash = decoded_path.find('/')
        if first_slash != -1:
            # Extract everything after the remote identifier
            decoded_path = decoded_path[first_slash + 1:]

    # Remove any leading slashes
    decoded_path = decoded_path.lstrip('/')

    return decoded_path

def recover_file(resource_path:str, contents):
    relative_path = clean_file(resource_path)
    # Constructing the new path within the 'Recovery' folder
    new_path = os.path.join('Recovery', relative_path)

    # Creating the directory structure if it doesn't exist
    os.makedirs(os.path.dirname(new_path), exist_ok=True)

    # Writing the file contents
    with open(new_path, 'w', encoding='utf-8') as f:
        f.write(contents)

    print(f"File created at: {new_path}")

def get_vscode_path():
  """
  Gets the path to the VS Code or Cursor directory across different operating systems.

  Returns:
      str: The path to the VS Code/Cursor directory, including the "User/History" folder.
  """

  if os.name == 'nt':  # Windows
    # Check for Cursor first
    cursor_dir = os.path.join(os.environ['APPDATA'], '.cursor-server', 'data')
    if os.path.exists(os.path.join(cursor_dir, 'User', 'History')):
      return os.path.join(cursor_dir, 'User', 'History')
    # Fall back to VS Code
    code_dir = os.path.join(os.environ['APPDATA'], 'Code')
  elif os.name == 'posix':  # macOS or Linux
    if 'HOME' in os.environ:
      home_dir = os.environ['HOME']

      # Check for Cursor first
      cursor_dir = os.path.join(home_dir, '.cursor-server', 'data')
      if os.path.exists(os.path.join(cursor_dir, 'User', 'History')):
        return os.path.join(cursor_dir, 'User', 'History')

      # Check for VS Code in macOS location
      if os.path.exists(os.path.join(home_dir, 'Library', 'Application Support', 'Code')):
        code_dir = os.path.join(home_dir, 'Library', 'Application Support', 'Code')
      else:
        # Linux VS Code location
        code_dir = os.path.join(home_dir, '.config', 'Code')
    else:
      raise EnvironmentError('Could not determine home directory')
  else:
    raise EnvironmentError('Unsupported operating system')

  return os.path.join(code_dir, 'User', 'History')


class Recover:
    @staticmethod
    def print_files(search_term):
        xs = []
        base_folder = get_vscode_path()
        for folder in os.listdir(base_folder):
            if not folder.startswith("_recovery"):
                entries_path = os.path.join(base_folder, folder, 'entries.json')
                if os.path.exists(entries_path):
                    try:
                        with open(entries_path, 'r') as f:
                            content = f.read()
                            if not content.strip():  # Skip empty files
                                continue
                            data = json.loads(content)
                            if 'resource' in data and search_term in data['resource']:
                                xs.append("found "+  clean_file(data['resource']))
                    except (json.JSONDecodeError, KeyError) as e:
                        print(f"Warning: Skipping corrupted entries.json in {folder}: {e}")
                        continue
        xs.sort()
        for x in xs:
            print(x)

    @staticmethod
    def restore_files(search_term):
        vs_folder = get_vscode_path()
        base_folder = os.getcwd()

        for folder in os.listdir(vs_folder):
            if not folder.startswith("_recovery"):
                entries_path = os.path.join(vs_folder, folder, 'entries.json')
                if os.path.exists(entries_path):
                    try:
                        with open(entries_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if not content.strip():  # Skip empty files
                                continue
                            data = json.loads(content)
                            if 'resource' in data and search_term in data['resource']:
                                max_f = None
                                for x in data.get('entries', []):
                                    if not max_f:
                                      max_f = x
                                    elif max_f['timestamp'] < x['timestamp']:
                                      max_f = x
                                if max_f:
                                    with open(os.path.join(vs_folder, folder, max_f['id']), 'r', encoding='utf-8') as f:
                                        recover_file( data['resource'] , f.read())
                    except (json.JSONDecodeError, KeyError, IOError) as e:
                        print(f"Warning: Skipping corrupted or inaccessible file in {folder}: {e}")
                        continue


if __name__ == "__main__":
#    print(get_vscode_path())
    # Recover.print_files("/Chetan/Documents/tasks")
    Recover.restore_files("/Chetan/Documents/tasks")