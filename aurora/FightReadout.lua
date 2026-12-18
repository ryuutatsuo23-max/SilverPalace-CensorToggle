-- Record short intervals the two-second status writer would otherwise
-- miss. Only count the steep upward view, not cinematic/ordinary samples.
-- No input, lens or fade writes. A request is not proof of opacity.
local function traceLowAngle(result)
    if not combat.input or combat.input < 70 then return end
    local low = combat.low
    if not low or low.visit ~= combat.returns then
        low = {visit=combat.returns,peak=0,held=0,waiting=0,blocked=0,reason="none"}
        combat.low = low
    end
    low.peak = math.max(low.peak, combat.input)
    if result == "protected" or result == "pullback" then
        low.held = low.held + 1
    elseif result == "settling" then
        low.waiting = low.waiting + 1
    else
        low.blocked = low.blocked + 1
        low.reason, low.input, low.view, low.lens = result, combat.input, combat.pitch, combat.lens
    end
end

local function lowAngleReport()
    local low = combat.low
    if not low then return "steep combat=unseen" end
    local function number(n) return n and ("%.1f"):format(n) or "?" end
    return ("steep combat=peak %s protected %d settling %d blocked %d last %s input %s view %s fov %s"):format(
        number(low.peak), low.held, low.waiting, low.blocked, low.reason,
        number(low.input), number(low.view), number(low.lens))
end
