import os
from typing import List, Optional, Tuple

import gradio

from facefusion import logger, process_manager, state_manager, translator
from facefusion.args import collect_step_args
from facefusion.core import process_step
from facefusion.filesystem import get_file_extension, is_directory, is_file, is_image, is_video, resolve_csv_file_list
from facefusion.jobs import job_helper, job_manager, job_runner, job_store
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.ui_helper import suggest_output_path
from facefusion.types import Args

CSV_BATCH_FILE : Optional[gradio.File] = None
CSV_BATCH_INFO : Optional[gradio.Markdown] = None
CSV_BATCH_START_BUTTON : Optional[gradio.Button] = None
CSV_BATCH_STOP_BUTTON : Optional[gradio.Button] = None
CSV_BATCH_PROGRESS : Optional[gradio.Markdown] = None


def render() -> None:
	global CSV_BATCH_FILE
	global CSV_BATCH_INFO
	global CSV_BATCH_START_BUTTON
	global CSV_BATCH_STOP_BUTTON
	global CSV_BATCH_PROGRESS

	CSV_BATCH_FILE = gradio.File(
		label = translator.get('uis.target_file') + ' (CSV Batch)',
		file_types = ['.csv']
	)
	CSV_BATCH_INFO = gradio.Markdown(
		value = '**Upload a CSV file with target file paths (one per line, first column)**\n\n'
		        '**⚠️ Important:**\n'
		        '1. Configure all settings FIRST (Face Detector, Face Selector, Processors, Output Options, etc.)\n'
		        '2. Then upload your CSV file\n'
		        '3. All configured settings will be applied to each file in the CSV',
		visible = True
	)
	CSV_BATCH_START_BUTTON = gradio.Button(
		value = 'Process CSV Batch',
		variant = 'primary',
		size = 'sm'
	)
	CSV_BATCH_STOP_BUTTON = gradio.Button(
		value = 'Stop',
		variant = 'stop',
		size = 'sm',
		visible = False
	)
	CSV_BATCH_PROGRESS = gradio.Markdown(
		value = None,
		visible = False
	)
	register_ui_component('csv_batch_file', CSV_BATCH_FILE)
	register_ui_component('csv_batch_info', CSV_BATCH_INFO)
	register_ui_component('csv_batch_start_button', CSV_BATCH_START_BUTTON)
	register_ui_component('csv_batch_stop_button', CSV_BATCH_STOP_BUTTON)
	register_ui_component('csv_batch_progress', CSV_BATCH_PROGRESS)


def listen() -> None:
	output_image = get_ui_component('output_image')
	output_video = get_ui_component('output_video')

	if CSV_BATCH_FILE and CSV_BATCH_START_BUTTON:
		CSV_BATCH_FILE.change(update_csv_info, inputs = CSV_BATCH_FILE, outputs = CSV_BATCH_INFO)
		CSV_BATCH_START_BUTTON.click(
			start_batch,
			outputs = [ CSV_BATCH_START_BUTTON, CSV_BATCH_STOP_BUTTON, CSV_BATCH_PROGRESS ]
		)
		
		# Build outputs list - only include output_image and output_video if they exist
		outputs_list = [ CSV_BATCH_START_BUTTON, CSV_BATCH_STOP_BUTTON, CSV_BATCH_PROGRESS ]
		if output_image:
			outputs_list.append(output_image)
		if output_video:
			outputs_list.append(output_video)
		
		CSV_BATCH_START_BUTTON.click(
			process_csv_batch,
			outputs = outputs_list
		)
		if CSV_BATCH_STOP_BUTTON:
			CSV_BATCH_STOP_BUTTON.click(
				stop_batch,
				outputs = [ CSV_BATCH_START_BUTTON, CSV_BATCH_STOP_BUTTON, CSV_BATCH_PROGRESS ]
			)


def update_csv_info(file : Optional[gradio.File]) -> gradio.Markdown:
	if not file or not file.name:
		return gradio.Markdown(value = '**Upload a CSV file with target file paths (one per line, first column)**', visible = True)

	csv_path = file.name
	if get_file_extension(csv_path) != '.csv':
		return gradio.Markdown(value = '**Error:** Please upload a CSV file', visible = True)

	csv_paths = resolve_csv_file_list(csv_path, check_exists = True)
	missing_files = state_manager.get_item('csv_missing_files') or []
	
	if csv_paths:
		state_manager.set_item('csv_batch_paths', csv_paths)
		state_manager.set_item('csv_batch_file', csv_path)
		info_text = f"**✅ CSV Loaded Successfully!**\n\n"
		info_text += f"**Total valid files:** {len(csv_paths)}\n\n"
		info_text += "**📋 Current Settings:**\n"
		# Show key settings that will be used
		processors = state_manager.get_item('processors') or []
		if processors:
			info_text += f"- Processors: {', '.join(processors)}\n"
		face_detector = state_manager.get_item('face_detector_model')
		if face_detector:
			info_text += f"- Face Detector: {face_detector}\n"
		face_selector_mode = state_manager.get_item('face_selector_mode')
		if face_selector_mode:
			info_text += f"- Face Selector: {face_selector_mode}\n"
		info_text += "\n"
		if missing_files:
			info_text += f"**⚠️ Missing files:** {len(missing_files)}\n"
		info_text += "\n**Sample files (first 5):**\n"
		for i, path in enumerate(csv_paths[:5], 1):  # Show first 5 files
			# Show just filename for long paths
			from facefusion.filesystem import get_file_name
			filename = get_file_name(path) or os.path.basename(path)
			info_text += f"{i}. `{filename}`\n"
		if len(csv_paths) > 5:
			info_text += f"\n... and {len(csv_paths) - 5} more file(s)\n"
		if missing_files:
			info_text += f"\n**⚠️ Warning:** {len(missing_files)} file(s) in CSV do not exist and were skipped.\n"
			info_text += "**Missing files (first 3):**\n"
			for i, path in enumerate(missing_files[:3], 1):
				filename = os.path.basename(path)
				info_text += f"{i}. `{filename}`\n"
			if len(missing_files) > 3:
				info_text += f"... and {len(missing_files) - 3} more\n"
		info_text += f"\n**Ready to process!** Click 'Process CSV Batch' to start."
		return gradio.Markdown(value = info_text, visible = True)
	else:
		# No valid files found - show detailed error
		error_text = "**❌ Error:** No valid files found in CSV.\n\n"
		if missing_files:
			error_text += f"**Found {len(missing_files)} file path(s) in CSV, but none exist:**\n\n"
			for i, path in enumerate(missing_files[:5], 1):
				filename = os.path.basename(path)
				error_text += f"{i}. `{filename}`\n"
				error_text += f"   Path: `{path}`\n\n"
			if len(missing_files) > 5:
				error_text += f"... and {len(missing_files) - 5} more\n\n"
			error_text += "**Please check:**\n"
			error_text += "- File paths are correct\n"
			error_text += "- Files exist at the specified locations\n"
			error_text += "- File paths are in the first column of CSV"
		else:
			error_text += "**Please check:**\n"
			error_text += "- CSV file format is correct\n"
			error_text += "- File paths are in the first column\n"
			error_text += "- Each line contains one file path"
		
		state_manager.clear_item('csv_batch_paths')
		state_manager.clear_item('csv_batch_file')
		state_manager.clear_item('csv_missing_files')
		return gradio.Markdown(value = error_text, visible = True)


def start_batch() -> Tuple[gradio.Button, gradio.Button, gradio.Markdown]:
	return gradio.Button(visible = False), gradio.Button(visible = True), gradio.Markdown(value = "**Processing batch...**", visible = True)


def stop_batch() -> Tuple[gradio.Button, gradio.Button, gradio.Markdown]:
	process_manager.stop()
	return gradio.Button(visible = True), gradio.Button(visible = False), gradio.Markdown(value = "**Stopped**", visible = True)


def process_csv_batch() -> Tuple:
	output_image = get_ui_component('output_image')
	output_video = get_ui_component('output_video')
	
	csv_paths = state_manager.get_item('csv_batch_paths')
	
	# Helper function to build return tuple
	def build_return(button_visible: bool, stop_visible: bool, progress_text: str, image_value = None, video_value = None, image_visible = False, video_visible = False):
		result = [
			gradio.Button(visible = button_visible),
			gradio.Button(visible = stop_visible),
			gradio.Markdown(value = progress_text, visible = True)
		]
		if output_image:
			if image_value is not None:
				result.append(gradio.Image(value = image_value, visible = image_visible))
			else:
				result.append(gradio.Image(value = None, visible = False))
		if output_video:
			if video_value is not None:
				result.append(gradio.Video(value = video_value, visible = video_visible))
			else:
				result.append(gradio.Video(value = None, visible = False))
		return tuple(result)
	
	if not csv_paths:
		return build_return(True, False, "**Error:** No CSV files loaded")

	# Get source paths
	source_paths = state_manager.get_item('source_paths')
	if not source_paths:
		return build_return(True, False, "**Error:** Please select source file(s) first")

	# Get output path
	output_path = state_manager.get_item('output_path')
	if not output_path or not is_directory(output_path):
		return build_return(True, False, "**Error:** Please specify an output directory")

	# Initialize jobs
	if not job_manager.init_jobs(state_manager.get_item('jobs_path')):
		return build_return(True, False, "**Error:** Failed to initialize jobs")

	# Create job
	job_id = job_helper.suggest_job_id('csv_batch')
	
	if not job_manager.create_job(job_id):
		return build_return(True, False, f"**Error:** Failed to create job {job_id}")

	# Sync ALL settings from UI to state_manager before processing
	# This ensures all configuration changes in UI are captured
	for key in job_store.get_job_keys():
		state_manager.sync_item(key)  # type:ignore[arg-type]
	
	# Also sync step keys to ensure all UI settings are captured
	for key in job_store.get_step_keys():
		state_manager.sync_item(key)  # type:ignore[arg-type]

	# Add steps for each target file
	success_count = 0
	failed_count = 0
	output_files = []  # Store all output file paths
	
	for index, target_path in enumerate(csv_paths):
		# Collect step args fresh for each file to ensure all settings are included
		step_args = collect_step_args()
		step_args['source_paths'] = source_paths
		step_args['target_path'] = target_path
		
		# Fix trim_frame for each video individually
		# Problem: trim_frame settings are based on the first video loaded in UI, 
		# but each video in CSV has different frame count
		# Solution: For CSV batch processing, always reset trim_frame to None 
		# to process each video in full (unless user explicitly wants to trim all videos the same way)
		if is_video(target_path):
			# For CSV batch, reset trim_frame to process full videos
			# This prevents shorter videos from being cut incorrectly
			step_args['trim_frame_start'] = None
			step_args['trim_frame_end'] = None
			
			# Note: If user wants to trim videos, they should use trim_frame settings
			# but be aware it will apply to ALL videos in the batch
			# For per-video trimming, use separate CSV files or process individually
		
		# Generate unique output path for each target
		if is_directory(output_path):
			# Create unique filename based on target filename
			from facefusion.filesystem import get_file_name, get_file_extension
			target_name = get_file_name(target_path) or f"output_{index}"
			target_ext = get_file_extension(target_path) or '.mp4'
			# Add index to ensure uniqueness
			output_filename = f"{target_name}_processed_{index}{target_ext}"
			step_args['output_path'] = os.path.join(output_path, output_filename)
		else:
			# If output is a file pattern, try to format it
			try:
				from facefusion.filesystem import get_file_name, get_file_extension
				step_args['output_path'] = output_path.format(
					index = index,
					target_name = get_file_name(target_path),
					target_extension = get_file_extension(target_path)
				)
			except:
				from facefusion.filesystem import get_file_name, get_file_extension
				target_name = get_file_name(target_path) or f"output_{index}"
				target_ext = get_file_extension(target_path) or '.mp4'
				output_filename = f"{target_name}_processed_{index}{target_ext}"
				output_dir = os.path.dirname(output_path) or '.'
				step_args['output_path'] = os.path.join(output_dir, output_filename)
		
		# Store output path for later display
		output_files.append(step_args['output_path'])

		if job_manager.add_step(job_id, step_args):
			success_count += 1
		else:
			failed_count += 1

	# Submit and run job
	if success_count > 0:
		if job_manager.submit_job(job_id):
			# Run the job
			if job_runner.run_job(job_id, process_step):
				progress_text = f"**Batch Complete!**\n\n"
				progress_text += f"✅ Successfully processed: {success_count} file(s)\n"
				if failed_count > 0:
					progress_text += f"❌ Failed: {failed_count} file(s)\n"
				
				# Check which output files actually exist
				existing_outputs = []
				for out_file in output_files:
					if is_file(out_file):
						existing_outputs.append(out_file)
				
				if existing_outputs:
					progress_text += f"\n**Output files ({len(existing_outputs)}):**\n"
					for i, out_file in enumerate(existing_outputs[:10], 1):
						filename = os.path.basename(out_file)
						progress_text += f"{i}. `{filename}`\n"
					if len(existing_outputs) > 10:
						progress_text += f"... and {len(existing_outputs) - 10} more\n"
					progress_text += f"\n**Output directory:** `{output_path}`\n"
				
				# Get the last output file for preview
				last_output = None
				if existing_outputs:
					last_output = existing_outputs[-1]
					
					if last_output and is_image(last_output):
						return build_return(True, False, progress_text, image_value = last_output, image_visible = True)
					elif last_output and is_video(last_output):
						return build_return(True, False, progress_text, video_value = last_output, video_visible = True)
				
				return build_return(True, False, progress_text)
			else:
				return build_return(True, False, f"**Error:** Job {job_id} failed to run")
		else:
			return build_return(True, False, f"**Error:** Failed to submit job {job_id}")
	else:
		return build_return(True, False, "**Error:** No steps were added to the job")

