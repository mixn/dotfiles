-- things.applescript: one triage action against Things 3, called by apply_plan.py.
--
--   osascript things.applescript file     <id> <title> <area> <project> <tag> <when> <deadline>
--   osascript things.applescript create   <title> <notes> <area> <project> <tag> <when> <deadline>
--   osascript things.applescript complete <id>
--   osascript things.applescript cancel   <id>
--
-- Empty strings mean "leave as is". <when> is anytime | today | someday | keep | YYYY-MM-DD.
--
-- Gotchas learned the hard way:
--   * AppleScript identifiers are case-insensitive, so a variable like tO is the keyword `to`.
--   * `projects of area` does not work; set `project of <to do>` by project name instead.
--   * Checklists are not scriptable at all.
--   * Moving a dated to-do to Anytime drops its date, hence `keep`.

on run argv
	set op to item 1 of argv
	if op is "file" then
		return placeTodo(item 2 of argv, item 3 of argv, item 4 of argv, item 5 of argv, item 6 of argv, item 7 of argv, item 8 of argv)
	else if op is "create" then
		set newId to createTodo(item 2 of argv, item 3 of argv)
		set whenValue to item 7 of argv
		if whenValue is "" or whenValue is "keep" then set whenValue to "anytime"
		return "created | " & placeTodo(newId, "", item 4 of argv, item 5 of argv, item 6 of argv, whenValue, item 8 of argv)
	else if op is "complete" then
		return setStatus(item 2 of argv, "completed")
	else if op is "cancel" then
		return setStatus(item 2 of argv, "canceled")
	else
		error "unknown op: " & op
	end if
end run

on toDate(isoText)
	set oldDelims to AppleScript's text item delimiters
	set AppleScript's text item delimiters to "-"
	set parts to text items of isoText
	set AppleScript's text item delimiters to oldDelims
	set d to current date
	set day of d to 1
	set year of d to (item 1 of parts) as integer
	set month of d to (item 2 of parts) as integer
	set day of d to (item 3 of parts) as integer
	set time of d to 0
	return d
end toDate

on hasTag(tagList, tagName)
	set oldDelims to AppleScript's text item delimiters
	set AppleScript's text item delimiters to ", "
	set names to text items of tagList
	set AppleScript's text item delimiters to oldDelims
	repeat with n in names
		if (contents of n) is tagName then return true
	end repeat
	return false
end hasTag

on createTodo(titleText, noteText)
	tell application "Things3"
		set newTodo to make new to do with properties {name:titleText, notes:noteText}
		return id of newTodo
	end tell
end createTodo

on placeTodo(todoId, newTitle, areaName, projectName, tagName, whenValue, deadlineValue)
	tell application "Things3"
		set t to to do id todoId
		if newTitle is not "" then set name of t to newTitle
		if projectName is not "" then
			set project of t to project projectName
		else if areaName is not "" then
			set area of t to area areaName
		end if
		if tagName is not "" then
			set currentTags to tag names of t
			if currentTags is "" then
				set tag names of t to tagName
			else if not (my hasTag(currentTags, tagName)) then
				set tag names of t to currentTags & ", " & tagName
			end if
		end if
	end tell

	if whenValue is "anytime" then
		tell application "Things3" to move (to do id todoId) to list "Anytime"
	else if whenValue is "today" then
		tell application "Things3" to move (to do id todoId) to list "Today"
	else if whenValue is "someday" then
		tell application "Things3" to move (to do id todoId) to list "Someday"
	else if whenValue is not "keep" and whenValue is not "" then
		set startDate to my toDate(whenValue)
		tell application "Things3" to schedule (to do id todoId) for startDate
	end if

	if deadlineValue is not "" then
		set dueDate to my toDate(deadlineValue)
		tell application "Things3" to set due date of (to do id todoId) to dueDate
	end if

	tell application "Things3"
		set t to to do id todoId
		set home to "(no area)"
		try
			set home to name of project of t
		end try
		if home is "(no area)" then
			try
				set home to name of area of t
			end try
		end if
		return "ok | " & (name of t) & " | " & home & " | tags: " & (tag names of t) & " | id " & todoId
	end tell
end placeTodo

on setStatus(todoId, newStatus)
	tell application "Things3"
		set t to to do id todoId
		if newStatus is "completed" then
			set status of t to completed
		else
			set status of t to canceled
		end if
		return "ok | " & (name of t) & " | " & newStatus
	end tell
end setStatus
