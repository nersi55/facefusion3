import csv
import glob
import os
import shutil
from typing import List, Optional

import facefusion.choices


def get_file_size(file_path : str) -> int:
	if is_file(file_path):
		return os.path.getsize(file_path)
	return 0


def get_file_name(file_path : str) -> Optional[str]:
	file_name, _ = os.path.splitext(os.path.basename(file_path))

	if file_name:
		return file_name
	return None


def get_file_extension(file_path : str) -> Optional[str]:
	_, file_extension = os.path.splitext(file_path)

	if file_extension:
		return file_extension.lower()
	return None


def get_file_format(file_path : str) -> Optional[str]:
	file_extension = get_file_extension(file_path)

	if file_extension:
		if file_extension == '.jpg':
			return 'jpeg'
		if file_extension == '.tif':
			return 'tiff'
		if file_extension == '.mpg':
			return 'mpeg'
		return file_extension.lstrip('.')
	return None


def same_file_extension(first_file_path : str, second_file_path : str) -> bool:
	first_file_extension = get_file_extension(first_file_path)
	second_file_extension = get_file_extension(second_file_path)

	if first_file_extension and second_file_extension:
		return get_file_extension(first_file_path) == get_file_extension(second_file_path)
	return False


def is_file(file_path : str) -> bool:
	if file_path:
		return os.path.isfile(file_path)
	return False


def is_audio(audio_path : str) -> bool:
	return is_file(audio_path) and get_file_format(audio_path) in facefusion.choices.audio_formats


def has_audio(audio_paths : List[str]) -> bool:
	if audio_paths:
		return any(map(is_audio, audio_paths))
	return False


def are_audios(audio_paths : List[str]) -> bool:
	if audio_paths:
		return all(map(is_audio, audio_paths))
	return False


def is_image(image_path : str) -> bool:
	return is_file(image_path) and get_file_format(image_path) in facefusion.choices.image_formats


def has_image(image_paths : List[str]) -> bool:
	if image_paths:
		return any(is_image(image_path) for image_path in image_paths)
	return False


def are_images(image_paths : List[str]) -> bool:
	if image_paths:
		return all(map(is_image, image_paths))
	return False


def is_video(video_path : str) -> bool:
	return is_file(video_path) and get_file_format(video_path) in facefusion.choices.video_formats


def has_video(video_paths : List[str]) -> bool:
	if video_paths:
		return any(map(is_video, video_paths))
	return False


def are_videos(video_paths : List[str]) -> bool:
	if video_paths:
		return all(map(is_video, video_paths))
	return False


def filter_audio_paths(paths : List[str]) -> List[str]:
	if paths:
		return [ path for path in paths if is_audio(path) ]
	return []


def filter_image_paths(paths : List[str]) -> List[str]:
	if paths:
		return [ path for path in paths if is_image(path) ]
	return []


def copy_file(file_path : str, move_path : str) -> bool:
	if is_file(file_path):
		shutil.copy(file_path, move_path)
		return is_file(move_path)
	return False


def move_file(file_path : str, move_path : str) -> bool:
	if is_file(file_path):
		shutil.move(file_path, move_path)
		return not is_file(file_path) and is_file(move_path)
	return False


def remove_file(file_path : str) -> bool:
	if is_file(file_path):
		os.remove(file_path)
		return not is_file(file_path)
	return False


def resolve_file_paths(directory_path : str) -> List[str]:
	file_paths : List[str] = []

	if is_directory(directory_path):
		file_names_and_extensions = sorted(os.listdir(directory_path))

		for file_name_and_extension in file_names_and_extensions:
			if not file_name_and_extension.startswith(('.', '__')):
				file_path = os.path.join(directory_path, file_name_and_extension)
				file_paths.append(file_path)

	return file_paths


def resolve_file_pattern(file_pattern : str) -> List[str]:
	if in_directory(file_pattern):
		return sorted(glob.glob(file_pattern))
	return []


def is_directory(directory_path : str) -> bool:
	if directory_path:
		return os.path.isdir(directory_path)
	return False


def in_directory(file_path : str) -> bool:
	if file_path:
		directory_path = os.path.dirname(file_path)
		if directory_path:
			return not is_directory(file_path) and is_directory(directory_path)
	return False


def create_directory(directory_path : str) -> bool:
	if directory_path and not is_file(directory_path):
		os.makedirs(directory_path, exist_ok = True)
		return is_directory(directory_path)
	return False


def remove_directory(directory_path : str) -> bool:
	if is_directory(directory_path):
		shutil.rmtree(directory_path, ignore_errors = True)
		return not is_directory(directory_path)
	return False


def resolve_relative_path(path : str) -> str:
	return os.path.abspath(os.path.join(os.path.dirname(__file__), path))


def resolve_csv_file_list(csv_path : str, check_exists : bool = True) -> List[str]:
	"""Parse a CSV file and return a list of file paths.
	
	The CSV can have:
	- One column with file paths (absolute or relative)
	- Multiple columns, where the first column contains file paths
	- Headers are automatically skipped if the first row doesn't contain valid file paths
	- Supports paths like: /Users/name/path/to/file.mp4
	
	Args:
		csv_path: Path to the CSV file
		check_exists: If True, only return paths to files that exist. If False, return all paths.
	
	Returns:
		List of file paths
	"""
	file_paths : List[str] = []
	missing_files : List[str] = []
	
	if not is_file(csv_path):
		return file_paths
	
	try:
		with open(csv_path, 'r', encoding = 'utf-8') as csv_file:
			# Read first line to check format
			first_line = csv_file.readline().strip()
			csv_file.seek(0)
			
			# If first line looks like a file path (starts with / or contains path separators),
			# treat it as a simple line-by-line file, not CSV
			if first_line.startswith('/') or os.path.sep in first_line:
				# Simple line-by-line format - read directly
				for line in csv_file:
					file_path = line.strip().strip('"').strip("'")
					if not file_path:
						continue
					
					# Skip header if it looks like one
					if file_path.lower() in ['path', 'file', 'target', 'source', 'url', 'link', 'target_path']:
						continue
					
					# Resolve relative paths
					if not os.path.isabs(file_path):
						csv_dir = os.path.dirname(os.path.abspath(csv_path))
						file_path = os.path.join(csv_dir, file_path)
					
					file_path = os.path.normpath(file_path)
					file_path = os.path.abspath(file_path)
					
					if is_file(file_path):
						file_paths.append(file_path)
					else:
						if not check_exists:
							file_paths.append(file_path)
						else:
							missing_files.append(file_path)
			else:
				# Try to detect delimiter for CSV format
				sample = csv_file.read(1024)
				csv_file.seek(0)
				sniffer = csv.Sniffer()
				try:
					delimiter = sniffer.sniff(sample).delimiter
					# If delimiter is / and it's likely a path, use comma or tab instead
					if delimiter == '/' and '/' in first_line:
						# Try comma first
						if ',' in first_line:
							delimiter = ','
						elif '\t' in first_line:
							delimiter = '\t'
						else:
							# No delimiter found, treat as line-by-line
							delimiter = None
				except:
					delimiter = ','
				
				if delimiter is None:
					# Fall back to line-by-line reading
					for line in csv_file:
						file_path = line.strip().strip('"').strip("'")
						if not file_path:
							continue
						if file_path.lower() in ['path', 'file', 'target', 'source', 'url', 'link', 'target_path']:
							continue
						if not os.path.isabs(file_path):
							csv_dir = os.path.dirname(os.path.abspath(csv_path))
							file_path = os.path.join(csv_dir, file_path)
						file_path = os.path.normpath(file_path)
						file_path = os.path.abspath(file_path)
						if is_file(file_path):
							file_paths.append(file_path)
						else:
							if not check_exists:
								file_paths.append(file_path)
							else:
								missing_files.append(file_path)
				else:
					# Use CSV reader for proper CSV format
					reader = csv.reader(csv_file, delimiter = delimiter)
					first_row_skipped = False
					
					for row_index, row in enumerate(reader):
						if not row:
							continue
						
						# Get the first column (file path)
						file_path = row[0].strip().strip('"').strip("'")
						
						if not file_path:
							continue
						
						# Skip header row if it doesn't look like a file path
						if row_index == 0 and not first_row_skipped:
							header_keywords = ['path', 'file', 'target', 'source', 'url', 'link']
							lower_path = file_path.lower()
							if (any(keyword in lower_path for keyword in header_keywords) and 
								not os.path.isabs(file_path) and 
								os.path.sep not in file_path and
								not is_file(file_path)):
								first_row_skipped = True
								continue
						
						# Resolve relative paths relative to CSV file location
						if not os.path.isabs(file_path):
							csv_dir = os.path.dirname(os.path.abspath(csv_path))
							file_path = os.path.join(csv_dir, file_path)
						
						# Normalize the path (resolve .. and .)
						file_path = os.path.normpath(file_path)
						file_path = os.path.abspath(file_path)
						
						# Check if file exists
						if is_file(file_path):
							file_paths.append(file_path)
						else:
							if not check_exists:
								# Add even if doesn't exist (user's choice)
								file_paths.append(file_path)
							else:
								missing_files.append(file_path)
	
	except Exception as e:
		# Log error if needed
		pass
	
	# Store missing files info for UI display
	if missing_files and check_exists:
		import facefusion.state_manager as sm
		sm.set_item('csv_missing_files', missing_files)
	
	return file_paths
