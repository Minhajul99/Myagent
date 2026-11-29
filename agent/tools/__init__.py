from .files import list_dir, read_file, search_files, write_file
from .pdf import pdf_info, read_pdf, search_pdf
from .shell import run_command
from .web import fetch_page

# name the model uses -> real function. To add a tool: write it, then add it here.
TOOLS = {
    f.__name__: f
    for f in (list_dir, read_file, search_files, write_file, pdf_info, search_pdf, read_pdf, run_command, fetch_page)
}
